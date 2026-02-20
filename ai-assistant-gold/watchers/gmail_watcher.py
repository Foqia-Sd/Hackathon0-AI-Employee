"""
Gmail watcher script with OAuth authentication for the Silver-tier Functional AI Assistant
"""

import base64
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .base_watcher import BaseWatcher, WatchResult
from ..models import Item
from ..vault_manager import VaultManager


class GmailWatcher(BaseWatcher):
    """
    Gmail watcher that connects to Gmail API using OAuth2 authentication
    and monitors for new emails.
    """

    # Gmail API scopes
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any]):
        super().__init__("GmailWatcher", vault_manager, config)

        # Gmail-specific configuration
        self.credentials_path = config.get('credentials_path', './config/gmail_credentials.json')
        self.token_path = config.get('token_path', './config/gmail_token.json')
        self.sender_filters = config.get('sender_filters', [])  # List of allowed senders
        self.label_filters = config.get('label_filters', [])    # List of labels to watch
        self.days_back = config.get('days_back', 1)            # How many days back to look

        # Gmail API service
        self.service = None

    def _perform_watch(self) -> WatchResult:
        """
        Perform a single watch operation to check for new Gmail messages.

        Returns:
            WatchResult containing success status, items found, and metadata
        """
        try:
            # Authenticate and get Gmail service
            self.service = self._authenticate_gmail()

            if not self.service:
                return WatchResult(
                    success=False,
                    items=[],
                    message="Failed to authenticate with Gmail"
                )

            # Get new messages
            new_messages = self._get_new_messages()

            # Convert messages to items
            items = []
            for msg in new_messages:
                item = self._convert_message_to_item(msg)
                if item:
                    items.append(item)

            return WatchResult(
                success=True,
                items=items,
                message=f"Found {len(items)} new messages",
                metadata={'messages_found': len(new_messages), 'items_created': len(items)}
            )

        except Exception as e:
            return WatchResult(
                success=False,
                items=[],
                message=f"Error watching Gmail: {str(e)}"
            )

    def _authenticate_gmail(self):
        """
        Authenticate with Gmail API using OAuth2.

        Returns:
            Gmail API service object or None if authentication fails
        """
        creds = None

        # Load existing token
        token_path = Path(self.token_path)
        if token_path.exists():
            creds = Credentials.from_authorized_user_file(token_path, self.SCOPES)

        # If there are no valid credentials, request authorization
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    # Token refresh failed, need to re-authenticate
                    creds = None

            if not creds:
                credentials_path = Path(self.credentials_path)
                if not credentials_path.exists():
                    print(f"Gmail credentials file not found at {self.credentials_path}")
                    print("Please download credentials.json from Google Cloud Console")
                    return None

                try:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        credentials_path, self.SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                except Exception as e:
                    print(f"Error during OAuth flow: {str(e)}")
                    return None

            # Save credentials for next run
            with open(token_path, 'w') as token:
                token.write(creds.to_json())

        try:
            service = build('gmail', 'v1', credentials=creds)
            return service
        except Exception as e:
            print(f"Error building Gmail service: {str(e)}")
            return None

    def _get_new_messages(self) -> List[Dict[str, Any]]:
        """
        Get new messages from Gmail.

        Returns:
            List of message objects
        """
        if not self.service:
            return []

        # Calculate the date to search from
        search_date = (datetime.now() - timedelta(days=self.days_back)).strftime('%Y/%m/%d')
        query = f'after:{search_date} is:unread'

        # Add sender filters if specified
        for sender in self.sender_filters:
            query += f' from:{sender}'

        # Add label filters if specified
        for label in self.label_filters:
            query += f' label:{label}'

        try:
            # Get message IDs
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=10  # Limit to 10 messages to avoid overwhelming
            ).execute()

            messages = results.get('messages', [])
            message_details = []

            for msg in messages:
                try:
                    # Get full message details
                    msg_detail = self.service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='full'
                    ).execute()

                    message_details.append(msg_detail)

                    # Mark as read after processing
                    self.service.users().messages().modify(
                        userId='me',
                        id=msg['id'],
                        body={'removeLabelIds': ['UNREAD']}
                    ).execute()

                except Exception as e:
                    print(f"Error getting message details: {str(e)}")
                    continue

            return message_details

        except HttpError as error:
            print(f"Gmail API error: {error}")
            return []
        except Exception as e:
            print(f"Error getting messages: {str(e)}")
            return []

    def _convert_message_to_item(self, message: Dict[str, Any]) -> Optional[Item]:
        """
        Convert a Gmail message to an Item.

        Args:
            message: Gmail message object

        Returns:
            Item object or None if conversion fails
        """
        try:
            headers = {}
            payload = message.get('payload', {})
            parts = payload.get('parts', [])

            # Extract headers
            for header in payload.get('headers', []):
                headers[header['name'].lower()] = header['value']

            # Extract subject and sender
            subject = headers.get('subject', 'No Subject')
            sender = headers.get('from', 'Unknown Sender')

            # Extract message body
            body = self._extract_body(parts)

            # Create content string
            content = f"From: {sender}\nSubject: {subject}\n\n{body}"

            # Create metadata
            metadata = {
                'gmail_id': message['id'],
                'gmail_thread_id': message.get('threadId', ''),
                'gmail_labels': [label['name'] for label in message.get('labelIds', [])],
                'gmail_received_time': headers.get('date', ''),
                'gmail_size_estimate': message.get('sizeEstimate', 0),
                'source_type': 'gmail',
                'gmail_was_unread': 'UNREAD' in message.get('labelIds', [])
            }

            # Create item
            item = Item(
                content=content,
                source=f"gmail:{message['id']}",
                metadata=metadata,
                tags=['gmail', 'email']
            )

            # Add sender as a tag if it matches a pattern
            import re
            email_match = re.search(r'<([^>]+)>', sender)
            if email_match:
                email_addr = email_match.group(1)
                item.tags.append(email_addr.split('@')[0])  # Add username as tag

            return item

        except Exception as e:
            print(f"Error converting message to item: {str(e)}")
            return None

    def _extract_body(self, parts: List[Dict[str, Any]]) -> str:
        """
        Extract body content from message parts.

        Args:
            parts: List of message parts

        Returns:
            Body content string
        """
        body = ""

        for part in parts:
            mimeType = part.get('mimeType', '')
            body_data = part.get('body', {}).get('data', '')

            if mimeType == 'text/plain' and body_data:
                # Decode base64 encoded body
                decoded_bytes = base64.urlsafe_b64decode(body_data.encode('ASCII'))
                body += decoded_bytes.decode('utf-8')
            elif mimeType == 'multipart/alternative' and 'parts' in part:
                # Recursively extract from alternative parts
                body += self._extract_body(part['parts'])
            elif mimeType.startswith('text/'):
                # For other text types, try to decode
                if body_data:
                    decoded_bytes = base64.urlsafe_b64decode(body_data.encode('ASCII'))
                    body += decoded_bytes.decode('utf-8')

        return body

    def save_credentials_template(self, credentials_path: str = "./config/gmail_credentials.json"):
        """
        Save a template for Gmail credentials file.

        Args:
            credentials_path: Path to save the template
        """
        template = {
            "installed": {
                "client_id": "YOUR_CLIENT_ID",
                "project_id": "your-project-id",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_secret": "YOUR_CLIENT_SECRET",
                "redirect_uris": ["http://localhost"]
            }
        }

        path = Path(credentials_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if not path.exists():
            with open(path, 'w') as f:
                json.dump(template, f, indent=2)
            print(f"Credentials template saved to {path}")
            print("Please replace YOUR_CLIENT_ID and YOUR_CLIENT_SECRET with actual values")
            print("from your Google Cloud Console project")


# Example usage:
if __name__ == "__main__":
    from ..vault_manager import VaultManager

    # Create a vault manager instance
    vault = VaultManager(Path("./vault"))

    # Example configuration
    config = {
        'credentials_path': './config/gmail_credentials.json',
        'token_path': './config/gmail_token.json',
        'poll_interval': 60,  # Check every minute
        'days_back': 1,
        'sender_filters': [],  # e.g., ['boss@company.com', 'notifications@service.com']
        'label_filters': []    # e.g., ['Important', 'Work']
    }

    # Create the Gmail watcher
    watcher = GmailWatcher(vault, config)

    # Save credentials template if needed
    watcher.save_credentials_template()

    print("Gmail watcher initialized.")
    print("To use this watcher, you need to:")
    print("1. Create a Google Cloud project and enable Gmail API")
    print("2. Download credentials.json and place it in the config directory")
    print("3. Run the watcher to complete OAuth authentication")

    # Test a single watch operation
    result = watcher.watch_once()
    print(f"Watch result: {result.message}")
    print(f"Items found: {len(result.items)}")