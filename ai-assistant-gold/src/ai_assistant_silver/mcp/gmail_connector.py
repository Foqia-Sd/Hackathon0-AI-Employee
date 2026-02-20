"""
Gmail MCP connector for sending emails for the Silver-tier Functional AI Assistant
"""

import asyncio
import base64
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import os
import pickle
from pathlib import Path

import google.auth
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from ..models import Item
from ..vault_manager import VaultManager


# Scopes required for Gmail API
SCOPES = ['https://www.googleapis.com/auth/gmail.send',
          'https://www.googleapis.com/auth/gmail.readonly']


@dataclass
class EmailResponse:
    """Response from Gmail API operations."""
    success: bool
    message_id: Optional[str] = None
    error_message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class GmailConnectorError(Exception):
    """Custom exception for Gmail connector operations."""
    pass


class GmailMCPConnector:
    """
    MCP connector for Gmail integration.
    Handles authentication, email composition, sending, and tracking.
    """

    def __init__(self, vault_manager: VaultManager, credentials_path: str = None, token_path: str = None):
        self.vault_manager = vault_manager
        self.credentials_path = credentials_path or "./credentials.json"
        self.token_path = token_path or "./token.pickle"
        self.service = None

        # Authenticate and build the service
        self.authenticate()

    def authenticate(self):
        """Authenticate with Google API using OAuth2."""
        creds = None

        # Load existing token if available
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)

        # If there are no valid credentials, request authorization
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    # If refresh fails, re-authenticate
                    creds = None

            if not creds:
                if not os.path.exists(self.credentials_path):
                    raise GmailConnectorError(
                        f"Credentials file not found at {self.credentials_path}. "
                        f"Please download it from Google Cloud Console."
                    )

                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Save the credentials for next run
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)

        self.service = build('gmail', 'v1', credentials=creds)

    def create_message(self, sender: str, to: str, subject: str,
                      message_text: str, cc: str = None, bcc: str = None,
                      html: bool = False) -> Dict[str, str]:
        """
        Create a message for an email.

        Args:
            sender: Email address of the sender
            to: Email address(es) of the recipient(s)
            subject: Subject of the email
            message_text: Text of the email
            cc: CC recipient(s)
            bcc: BCC recipient(s)
            html: Whether the message is in HTML format

        Returns:
            Message object
        """
        message = MIMEMultipart()
        message['to'] = to
        message['from'] = sender
        message['subject'] = subject

        if cc:
            message['cc'] = cc
        if bcc:
            message['bcc'] = bcc

        if html:
            msg = MIMEText(message_text, 'html')
        else:
            msg = MIMEText(message_text, 'plain')

        message.attach(msg)

        # Encode the message
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')

        return {'raw': raw_message}

    def create_html_message(self, sender: str, to: str, subject: str,
                           plain_text: str, html_text: str,
                           cc: str = None, bcc: str = None) -> Dict[str, str]:
        """
        Create an HTML email message with plain text alternative.

        Args:
            sender: Email address of the sender
            to: Email address(es) of the recipient(s)
            subject: Subject of the email
            plain_text: Plain text version of the email
            html_text: HTML version of the email
            cc: CC recipient(s)
            bcc: BCC recipient(s)

        Returns:
            Message object
        """
        message = MIMEMultipart('alternative')
        message['to'] = to
        message['from'] = sender
        message['subject'] = subject

        if cc:
            message['cc'] = cc
        if bcc:
            message['bcc'] = bcc

        # Create both plain text and HTML versions
        plain_part = MIMEText(plain_text, 'plain')
        html_part = MIMEText(html_text, 'html')

        message.attach(plain_part)
        message.attach(html_part)

        # Encode the message
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')

        return {'raw': raw_message}

    def create_message_from_template(self, template_name: str, template_vars: Dict[str, str],
                                    sender: str, to: str, cc: str = None, bcc: str = None) -> Dict[str, str]:
        """
        Create a message using a predefined template.

        Args:
            template_name: Name of the template to use
            template_vars: Variables to substitute in the template
            sender: Email address of the sender
            to: Email address(es) of the recipient(s)
            cc: CC recipient(s)
            bcc: BCC recipient(s)

        Returns:
            Message object
        """
        # Get the template
        template_content = self.get_template(template_name)

        # Substitute variables in the template
        subject = template_content['subject'].format(**template_vars)
        body = template_content['body'].format(**template_vars)

        # Create message based on template type
        if template_content.get('format') == 'html':
            return self.create_html_message(
                sender=sender,
                to=to,
                subject=subject,
                plain_text=body,
                html_text=template_content.get('html_body', body),
                cc=cc,
                bcc=bcc
            )
        else:
            return self.create_message(
                sender=sender,
                to=to,
                subject=subject,
                message_text=body,
                cc=cc,
                bcc=bcc
            )

    def send_message(self, user_id: str, message: Dict[str, str]) -> EmailResponse:
        """
        Send an email message.

        Args:
            user_id: User's email address (use 'me' for authenticated user)
            message: Message to be sent

        Returns:
            EmailResponse with success status and message ID
        """
        try:
            message = (self.service.users().messages().send(userId=user_id, body=message).execute())
            return EmailResponse(
                success=True,
                message_id=message.get('id'),
                data=message
            )
        except HttpError as error:
            return EmailResponse(
                success=False,
                error_message=f"An error occurred: {error}"
            )

    def _load_default_templates(self) -> Dict[str, Dict[str, str]]:
        """
        Load default email templates.

        Returns:
            Dictionary of templates
        """
        return {
            "welcome": {
                "subject": "Welcome to {organization}!",
                "body": "Dear {name},\n\nWelcome to {organization}! We're excited to have you on board.\n\nBest regards,\nThe Team",
                "format": "plain"
            },
            "notification": {
                "subject": "Notification: {title}",
                "body": "Hello,\n\nYou have received a notification regarding: {title}\n\nDetails: {details}\n\nPlease take the necessary action.\n\nBest regards",
                "format": "plain"
            },
            "business_update": {
                "subject": "Business Update: {topic}",
                "body": "Dear Colleagues,\n\nWe wanted to share an important update regarding {topic}.\n\nSummary: {summary}\n\nNext Steps: {next_steps}\n\nPlease let us know if you have any questions.\n\nBest regards",
                "format": "plain"
            },
            "meeting_invite": {
                "subject": "Meeting Invitation: {topic}",
                "body": "Dear {attendees},\n\nYou are invited to attend a meeting regarding {topic}.\n\nTime: {time}\nLocation: {location}\n\nAgenda: {agenda}\n\nPlease confirm your attendance.\n\nBest regards",
                "format": "html",
                "html_body": """
                <html>
                  <body>
                    <h2>Meeting Invitation: {topic}</h2>
                    <p>Dear {attendees},</p>
                    <p>You are invited to attend a meeting regarding <strong>{topic}</strong>.</p>
                    <ul>
                      <li><strong>Time:</strong> {time}</li>
                      <li><strong>Location:</strong> {location}</li>
                      <li><strong>Agenda:</strong> {agenda}</li>
                    </ul>
                    <p>Please confirm your attendance.</p>
                    <p>Best regards</p>
                  </body>
                </html>
                """
            },
            "report": {
                "subject": "{report_type} Report - {period}",
                "body": "Hello,\n\nPlease find attached the {report_type} for {period}.\n\nKey highlights:\n{highlights}\n\nSummary: {summary}\n\nBest regards",
                "format": "html",
                "html_body": """
                <html>
                  <body>
                    <h2>{report_type} Report - {period}</h2>
                    <p>Hello,</p>
                    <p>Please find attached the <strong>{report_type}</strong> for <em>{period}</em>.</p>
                    <h3>Key Highlights:</h3>
                    <p>{highlights}</p>
                    <h3>Summary:</h3>
                    <p>{summary}</p>
                    <p>Best regards</p>
                  </body>
                </html>
                """
            }
        }

    def __init__(self, vault_manager: VaultManager, credentials_path: str = None, token_path: str = None):
        self.vault_manager = vault_manager
        self.credentials_path = credentials_path or "./credentials.json"
        self.token_path = token_path or "./token_path"
        self.service = None
        self.templates = self._load_default_templates()

        # Authenticate and build the service
        self.authenticate()

    def add_template(self, name: str, template: Dict[str, str]) -> bool:
        """
        Add a new email template.

        Args:
            name: Name of the template
            template: Template definition with subject, body, and format

        Returns:
            True if successful, False otherwise
        """
        required_keys = ['subject', 'body']
        if not all(key in template for key in required_keys):
            return False

        # Set default format if not provided
        if 'format' not in template:
            template['format'] = 'plain'

        self.templates[name] = template
        return True

    def remove_template(self, name: str) -> bool:
        """
        Remove an email template.

        Args:
            name: Name of the template to remove

        Returns:
            True if successful, False otherwise
        """
        if name in self.templates:
            del self.templates[name]
            return True
        return False

    def get_template(self, name: str) -> Optional[Dict[str, str]]:
        """
        Get a template by name.

        Args:
            name: Name of the template

        Returns:
            Template dictionary or None if not found
        """
        return self.templates.get(name)

    def list_templates(self) -> List[str]:
        """
        Get a list of all template names.

        Returns:
            List of template names
        """
        return list(self.templates.keys())

    def send_from_template(self, template_name: str, template_vars: Dict[str, str],
                          to: str, sender: str = None, cc: str = None, bcc: str = None) -> EmailResponse:
        """
        Send an email using a predefined template.

        Args:
            template_name: Name of the template to use
            template_vars: Variables to substitute in the template
            to: Recipient email address
            sender: Sender email address (defaults to authenticated account)
            cc: CC recipients
            bcc: BCC recipients

        Returns:
            EmailResponse with success status and message ID
        """
        if not sender:
            # Get the authenticated user's email
            profile = self.service.users().getProfile(userId='me').execute()
            sender = profile.get('emailAddress', '')

        # Create message from template
        message = self.create_message_from_template(
            template_name=template_name,
            template_vars=template_vars,
            sender=sender,
            to=to,
            cc=cc,
            bcc=bcc
        )

        # Send the message
        return self.send_message('me', message)

    def save_templates(self, file_path: str) -> bool:
        """
        Save all templates to a file.

        Args:
            file_path: Path to save templates to

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.templates, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def load_templates(self, file_path: str) -> bool:
        """
        Load templates from a file.

        Args:
            file_path: Path to load templates from

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                loaded_templates = json.load(f)
                self.templates.update(loaded_templates)
            return True
        except Exception:
            return False

    def compose_email_with_ai_assistance(self, purpose: str, context: str, recipient: str = None,
                                        sender: str = None, tone: str = "professional") -> Dict[str, str]:
        """
        Compose an email with AI assistance based on purpose and context.

        Args:
            purpose: Purpose of the email
            context: Context or details for the email
            recipient: Recipient information
            sender: Sender information
            tone: Tone of the email ("professional", "casual", "formal", "friendly")

        Returns:
            Dictionary with subject and body
        """
        # This is a simplified version - in a real implementation, this would use an LLM
        # to generate appropriate email content based on the purpose and context

        subjects = {
            "update": f"Update on {purpose}",
            "request": f"Request: {purpose}",
            "notification": f"Notification: {purpose}",
            "meeting": f"Meeting: {purpose}",
            "follow_up": f"Follow-up: {purpose}",
            "thank_you": f"Thank you: {purpose}",
            "introduction": f"Introduction: {purpose}"
        }

        subject = subjects.get(purpose.lower(), f"{purpose.title()}")

        # Adjust tone
        tone_openers = {
            "professional": "Dear",
            "casual": "Hi",
            "formal": "Dear Sir/Madam",
            "friendly": "Hey"
        }

        opener = tone_openers.get(tone, "Dear")

        # Generate body based on purpose
        if purpose.lower() == "update":
            body = f"{opener} Team,\n\nI wanted to provide you with an update regarding {context}.\n\nPlease let me know if you have any questions.\n\nBest regards"
        elif purpose.lower() == "request":
            body = f"{opener} {recipient or 'Colleague'},\n\nI hope this email finds you well. I am writing to request your assistance with {context}.\n\nI would appreciate your response at your earliest convenience.\n\nThank you\nBest regards"
        elif purpose.lower() == "meeting":
            body = f"{opener} {recipient or 'Team'},\n\nI would like to invite you to a meeting regarding {context}.\n\nPlease let me know your availability.\n\nBest regards"
        else:
            body = f"{opener} {recipient or 'Colleague'},\n\nI am writing to discuss {context}.\n\n{purpose}\n\nBest regards"

        return {
            "subject": subject,
            "body": body
        }

    def request_email_approval(self, to: str, subject: str, body: str,
                             sender: str = None, cc: str = None, bcc: str = None,
                             html: bool = False, requested_by: str = "AI_Assistant") -> str:
        """
        Request approval for sending an email.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body
            sender: Sender email address
            cc: CC recipients
            bcc: BCC recipients
            html: Whether the body is HTML formatted
            requested_by: Entity requesting the approval

        Returns:
            Approval request ID
        """
        from uuid import uuid4
        from datetime import datetime
        import json

        # Create an approval request
        approval_request = {
            "id": str(uuid4()),
            "type": "email",
            "to": to,
            "subject": subject,
            "body": body,
            "sender": sender,
            "cc": cc,
            "bcc": bcc,
            "html": html,
            "requested_by": requested_by,
            "timestamp": datetime.now().isoformat(),
            "status": "pending"
        }

        # Save the approval request to the vault
        from ..models import Item, CategoryType
        item = Item(
            content=json.dumps(approval_request, indent=2),
            title=f"Email Approval: {subject}",
            source="gmail_connector",
            category=CategoryType.EMAIL
        )
        item.tags.extend(["email", "approval", "external-action"])

        # Save to the approvals directory in the vault
        approval_file_path = self.vault_manager.save_item(item, "approvals")

        return approval_request["id"]

    def request_template_email_approval(self, template_name: str, template_vars: Dict[str, str],
                                      to: str, sender: str = None, cc: str = None, bcc: str = None,
                                      requested_by: str = "AI_Assistant") -> str:
        """
        Request approval for sending an email using a template.

        Args:
            template_name: Name of the template to use
            template_vars: Variables to substitute in the template
            to: Recipient email address
            sender: Sender email address
            cc: CC recipients
            bcc: BCC recipients
            requested_by: Entity requesting the approval

        Returns:
            Approval request ID
        """
        # Get the template and substitute variables
        template_content = self.get_template(template_name)
        if not template_content:
            raise GmailConnectorError(f"Template '{template_name}' not found")

        subject = template_content['subject'].format(**template_vars)
        body = template_content['body'].format(**template_vars)

        # Request approval for the email
        return self.request_email_approval(
            to=to,
            subject=subject,
            body=body,
            sender=sender,
            cc=cc,
            bcc=bcc,
            html=template_content.get('format') == 'html',
            requested_by=requested_by
        )

    def get_pending_email_approvals(self) -> List[Dict[str, Any]]:
        """
        Get all pending email approval requests.

        Returns:
            List of pending approval requests
        """
        pending_approvals = []

        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        approval_request = json.loads(content)

                        # Only include pending requests
                        if approval_request.get("status") == "pending" and approval_request.get("type") == "email":
                            pending_approvals.append(approval_request)
                except Exception:
                    continue  # Skip invalid files

        return pending_approvals

    def approve_email_request(self, request_id: str, approved_by: str = "human_user") -> bool:
        """
        Approve an email approval request and send the email.

        Args:
            request_id: ID of the approval request
            approved_by: Who approved the request

        Returns:
            True if successful, False otherwise
        """
        # Find the approval request
        approval_request = self._find_approval_request(request_id)
        if not approval_request or approval_request.get("status") != "pending":
            return False

        # Update the approval request status
        approval_request["status"] = "approved"
        approval_request["approved_by"] = approved_by
        approval_request["approved_at"] = datetime.now().isoformat()

        # Save the updated approval request
        self._update_approval_request(approval_request)

        # Send the email
        response = self.send_email(
            to=approval_request["to"],
            subject=approval_request["subject"],
            body=approval_request["body"],
            sender=approval_request["sender"],
            cc=approval_request.get("cc"),
            bcc=approval_request.get("bcc"),
            html=approval_request.get("html", False)
        )

        # Update the approval request with the email response
        approval_request["email_response"] = {
            "success": response.success,
            "message_id": response.message_id,
            "error_message": response.error_message
        }

        # Save the final approval request
        self._update_approval_request(approval_request)

        return response.success

    def reject_email_request(self, request_id: str, rejection_reason: str = "") -> bool:
        """
        Reject an email approval request.

        Args:
            request_id: ID of the approval request
            rejection_reason: Reason for rejection

        Returns:
            True if successful, False otherwise
        """
        # Find the approval request
        approval_request = self._find_approval_request(request_id)
        if not approval_request or approval_request.get("status") != "pending":
            return False

        # Update the approval request status
        approval_request["status"] = "rejected"
        approval_request["rejection_reason"] = rejection_reason
        approval_request["rejected_at"] = datetime.now().isoformat()

        # Save the updated approval request
        self._update_approval_request(approval_request)

        return True

    def _find_approval_request(self, request_id: str) -> Optional[Dict[str, Any]]:
        """Find an approval request by its ID."""
        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob(f"*{request_id}*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        approval_request = json.loads(content)
                        if approval_request.get("id") == request_id:
                            return approval_request
                except Exception:
                    continue  # Skip invalid files

        return None

    def _update_approval_request(self, approval_request: Dict[str, Any]):
        """Update an existing approval request in the vault."""
        # Remove the old file first
        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob(f"*{approval_request['id']}*.json"):
                file_path.unlink()  # Remove the old file

        # Create an updated item
        from ..models import Item, CategoryType
        item = Item(
            content=json.dumps(approval_request, indent=2),
            title=f"Email Approval: {approval_request['subject']}",
            source="gmail_connector",
            category=CategoryType.EMAIL
        )
        item.tags.extend(["email", "approval", "external-action"])

        # Save the updated approval request
        self.vault_manager.save_item(item, "approvals")

    def track_email_delivery(self, message_id: str) -> Dict[str, Any]:
        """
        Track the delivery status of an email.

        Args:
            message_id: ID of the email message

        Returns:
            Dictionary with delivery status information
        """
        try:
            # Get the email from Gmail API
            email_data = self.get_email_by_id(message_id, format='full')

            # Extract delivery information
            delivery_status = {
                "message_id": message_id,
                "thread_id": email_data.get('threadId'),
                "label_ids": email_data.get('labelIds', []),
                "snippet": email_data.get('snippet', ''),
                "size_estimate": email_data.get('sizeEstimate'),
                "history_id": email_data.get('historyId'),
                "internal_date": email_data.get('internalDate'),
                "delivery_status": "delivered",  # Gmail doesn't provide detailed delivery status
                "status_details": "Email delivered to Gmail servers",
                "recipients": self._extract_recipients_from_email(email_data),
                "timestamp": datetime.now().isoformat()
            }

            # Save tracking information to vault
            from ..models import Item, CategoryType
            tracking_item = Item(
                content=json.dumps(delivery_status, indent=2),
                title=f"Email Delivery Tracking: {message_id}",
                source="gmail_connector",
                category=CategoryType.EMAIL
            )
            tracking_item.tags.extend(["email", "tracking", "delivery"])

            # Save to the tracking directory in the vault
            self.vault_manager.save_item(tracking_item, "tracking")

            return delivery_status

        except Exception as e:
            return {
                "message_id": message_id,
                "delivery_status": "error",
                "status_details": f"Error tracking email: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }

    def _extract_recipients_from_email(self, email_data: Dict[str, Any]) -> Dict[str, List[str]]:
        """
        Extract recipient information from email data.

        Args:
            email_data: Raw email data from Gmail API

        Returns:
            Dictionary with to, cc, bcc recipients
        """
        headers = {header['name']: header['value'] for header in email_data.get('payload', {}).get('headers', [])}

        return {
            "to": [addr.strip() for addr in headers.get('To', '').split(',')] if headers.get('To') else [],
            "cc": [addr.strip() for addr in headers.get('Cc', '').split(',')] if headers.get('Cc') else [],
            "bcc": [addr.strip() for addr in headers.get('Bcc', '').split(',')] if headers.get('Bcc') else []
        }

    def get_email_status(self, message_id: str) -> Dict[str, Any]:
        """
        Get the status of an email message.

        Args:
            message_id: ID of the email message

        Returns:
            Status information for the email
        """
        try:
            # Get the email from Gmail API
            email_data = self.get_email_by_id(message_id, format='minimal')

            status_info = {
                "message_id": message_id,
                "subject": self._get_header_value(email_data, 'Subject'),
                "from": self._get_header_value(email_data, 'From'),
                "to": self._get_header_value(email_data, 'To'),
                "date": self._get_header_value(email_data, 'Date'),
                "labels": email_data.get('labelIds', []),
                "size": email_data.get('sizeEstimate', 0),
                "status": "sent",  # From the sender's perspective
                "gmail_message_id": email_data.get('id'),
                "thread_id": email_data.get('threadId'),
                "timestamp": datetime.now().isoformat()
            }

            return status_info
        except Exception as e:
            return {
                "message_id": message_id,
                "status": "not_found",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    def _get_header_value(self, email_data: Dict[str, Any], header_name: str) -> str:
        """
        Get a specific header value from email data.

        Args:
            email_data: Raw email data from Gmail API
            header_name: Name of the header to retrieve

        Returns:
            Value of the header or empty string if not found
        """
        headers = email_data.get('payload', {}).get('headers', [])
        for header in headers:
            if header.get('name') == header_name:
                return header.get('value', '')
        return ''

    def batch_track_emails(self, message_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Track multiple emails in a batch.

        Args:
            message_ids: List of email message IDs to track

        Returns:
            List of tracking information for each email
        """
        tracking_results = []

        for message_id in message_ids:
            tracking_info = self.track_email_delivery(message_id)
            tracking_results.append(tracking_info)

        return tracking_results

    def get_tracked_emails(self, days_back: int = 7) -> List[Dict[str, Any]]:
        """
        Get tracked emails from the past N days.

        Args:
            days_back: Number of days back to look for tracked emails

        Returns:
            List of tracked email information
        """
        import os
        from datetime import timedelta

        tracked_emails = []
        tracking_dir = Path(self.vault_manager.vault_path) / "tracking"

        if tracking_dir.exists():
            cutoff_date = datetime.now() - timedelta(days=days_back)

            for file_path in tracking_dir.glob("*.json"):
                try:
                    # Check if file was modified recently
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))

                    if file_mtime >= cutoff_date:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            tracking_data = json.loads(content)
                            tracked_emails.append(tracking_data)
                except Exception:
                    continue  # Skip invalid files

        return tracked_emails

    def generate_delivery_report(self, days_back: int = 7) -> Dict[str, Any]:
        """
        Generate a delivery report for emails sent in the past N days.

        Args:
            days_back: Number of days back to include in the report

        Returns:
            Delivery report with statistics
        """
        tracked_emails = self.get_tracked_emails(days_back)

        # Count statuses
        status_counts = {}
        total_emails = len(tracked_emails)

        for email in tracked_emails:
            status = email.get('delivery_status', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1

        report = {
            "report_date": datetime.now().isoformat(),
            "days_back": days_back,
            "total_tracked_emails": total_emails,
            "status_breakdown": status_counts,
            "successful_deliveries": status_counts.get('delivered', 0),
            "failed_deliveries": status_counts.get('error', 0),
            "delivery_rate": (status_counts.get('delivered', 0) / total_emails * 100) if total_emails > 0 else 0
        }

        # Save report to vault
        from ..models import Item, CategoryType
        report_item = Item(
            content=json.dumps(report, indent=2),
            title=f"Email Delivery Report: {datetime.now().strftime('%Y-%m-%d')}",
            source="gmail_connector",
            category=CategoryType.EMAIL
        )
        report_item.tags.extend(["email", "report", "delivery"])

        # Save to the reports directory in the vault
        self.vault_manager.save_item(report_item, "reports")

        return report

    def send_email_with_approval(self, to: str, subject: str, body: str,
                               sender: str = None, cc: str = None, bcc: str = None,
                               html: bool = False, requested_by: str = "AI_Assistant") -> str:
        """
        Send an email with approval workflow.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body
            sender: Sender email address
            cc: CC recipients
            bcc: BCC recipients
            html: Whether the body is HTML formatted
            requested_by: Entity requesting the approval

        Returns:
            Approval request ID
        """
        return self.request_email_approval(
            to=to,
            subject=subject,
            body=body,
            sender=sender,
            cc=cc,
            bcc=bcc,
            html=html,
            requested_by=requested_by
        )

    def send_template_email_with_approval(self, template_name: str, template_vars: Dict[str, str],
                                        to: str, sender: str = None, cc: str = None, bcc: str = None,
                                        requested_by: str = "AI_Assistant") -> str:
        """
        Send an email using a template with approval workflow.

        Args:
            template_name: Name of the template to use
            template_vars: Variables to substitute in the template
            to: Recipient email address
            sender: Sender email address
            cc: CC recipients
            bcc: BCC recipients
            requested_by: Entity requesting the approval

        Returns:
            Approval request ID
        """
        return self.request_template_email_approval(
            template_name=template_name,
            template_vars=template_vars,
            to=to,
            sender=sender,
            cc=cc,
            bcc=bcc,
            requested_by=requested_by
        )

    def send_email(self, to: str, subject: str, body: str,
                   sender: str = None, cc: str = None, bcc: str = None,
                   html: bool = False) -> EmailResponse:
        """
        Send an email with the provided details.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body
            sender: Sender email address (defaults to authenticated account)
            cc: CC recipients
            bcc: BCC recipients
            html: Whether the body is HTML formatted

        Returns:
            EmailResponse with success status and message ID
        """
        if not sender:
            # Get the authenticated user's email
            profile = self.service.users().getProfile(userId='me').execute()
            sender = profile.get('emailAddress', '')

        # Create the message
        message = self.create_message(sender, to, subject, body, cc, bcc, html)

        # Send the message
        return self.send_message('me', message)

    def send_html_email(self, to: str, subject: str, plain_text: str,
                       html_text: str, sender: str = None,
                       cc: str = None, bcc: str = None) -> EmailResponse:
        """
        Send an HTML email with plain text alternative.

        Args:
            to: Recipient email address
            subject: Email subject
            plain_text: Plain text version of the email
            html_text: HTML version of the email
            sender: Sender email address (defaults to authenticated account)
            cc: CC recipients
            bcc: BCC recipients

        Returns:
            EmailResponse with success status and message ID
        """
        if not sender:
            # Get the authenticated user's email
            profile = self.service.users().getProfile(userId='me').execute()
            sender = profile.get('emailAddress', '')

        # Create the HTML message
        message = self.create_html_message(sender, to, subject, plain_text, html_text, cc, bcc)

        # Send the message
        return self.send_message('me', message)

    def get_email_by_id(self, message_id: str, format: str = 'full') -> Dict[str, Any]:
        """
        Get an email by its ID.

        Args:
            message_id: ID of the email message
            format: Format of the returned data ('minimal', 'full', 'raw', etc.)

        Returns:
            Email message data
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format=format
            ).execute()
            return message
        except HttpError as error:
            raise GmailConnectorError(f"Error retrieving email: {error}")

    def search_emails(self, query: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Search emails based on a query.

        Args:
            query: Search query (e.g., 'from:user@example.com subject:test')
            max_results: Maximum number of results to return

        Returns:
            List of email message data
        """
        try:
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])
            email_list = []

            for msg in messages:
                email_data = self.get_email_by_id(msg['id'], format='minimal')
                email_list.append(email_data)

            return email_list
        except HttpError as error:
            raise GmailConnectorError(f"Error searching emails: {error}")

    def get_sent_emails(self, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Get recently sent emails.

        Args:
            max_results: Maximum number of results to return

        Returns:
            List of sent email message data
        """
        return self.search_emails('from:me', max_results)

    def add_attachment_to_message(self, message: Dict[str, str], file_path: str) -> Dict[str, str]:
        """
        Add an attachment to an email message.

        Args:
            message: Existing message dictionary
            file_path: Path to the file to attach

        Returns:
            Updated message dictionary with attachment
        """
        # Decode the existing message
        decoded_message = base64.urlsafe_b64decode(message['raw'])

        # Create a multipart message from the existing message
        existing_msg = MIMEMultipart()
        existing_msg.attach(MIMEText(decoded_message.decode('utf-8')))

        # Create the attachment
        with open(file_path, "rb") as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())

        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename= {os.path.basename(file_path)}'
        )

        existing_msg.attach(part)

        # Re-encode the message
        raw_message = base64.urlsafe_b64encode(existing_msg.as_bytes()).decode('utf-8')
        return {'raw': raw_message}


# Example usage and testing
async def test_gmail_connector():
    """Test function for the Gmail connector."""
    print("Gmail Connector Test Suite")
    print("=" * 40)

    # Example of how to use the connector
    print("1. Connector initialization example:")
    print("# connector = GmailMCPConnector(vault_manager=vault)")

    print("\n2. Email sending example:")
    print("""
# Send a simple email
response = connector.send_email(
    to="recipient@example.com",
    subject="Test from AI Assistant",
    body="This is a test email sent by the AI assistant."
)

if response.success:
    print(f"Email sent successfully with ID: {response.message_id}")
else:
    print(f"Failed to send email: {response.error_message}")
""")

    print("\n3. HTML email example:")
    print("""
# Send an HTML email
html_body = '''
<html>
  <body>
    <h1>Hello from AI Assistant</h1>
    <p>This is an <b>HTML</b> email sent by the AI assistant.</p>
  </body>
</html>
'''

plain_body = "Hello from AI Assistant\\n\\nThis is an HTML email sent by the AI assistant."

response = connector.send_html_email(
    to="recipient@example.com",
    subject="HTML Test from AI Assistant",
    plain_text=plain_body,
    html_text=html_body
)
""")


if __name__ == "__main__":
    # Run the test
    asyncio.run(test_gmail_connector())