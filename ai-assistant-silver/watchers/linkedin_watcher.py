"""
LinkedIn watcher script with API authentication for the Silver-tier Functional AI Assistant
"""

import requests
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path

from .base_watcher import BaseWatcher, WatchResult
from ..models import Item
from ..vault_manager import VaultManager


class LinkedInWatcher(BaseWatcher):
    """
    LinkedIn watcher that connects to LinkedIn API using OAuth2 authentication
    and monitors for new posts, messages, or other activities.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any]):
        super().__init__("LinkedInWatcher", vault_manager, config)

        # LinkedIn-specific configuration
        self.access_token = config.get('access_token', '')
        self.access_token_path = config.get('access_token_path', './config/linkedin_token.json')
        self.api_base_url = 'https://api.linkedin.com/v2'
        self.poll_interval = config.get('poll_interval', 300)  # Default to 5 minutes for LinkedIn
        self.feed_types = config.get('feed_types', ['network', 'mentions'])  # What to watch
        self.days_back = config.get('days_back', 1)  # How many days back to look

        # Load access token if not provided
        if not self.access_token:
            self._load_access_token()

    def _load_access_token(self):
        """Load access token from file if available."""
        try:
            token_path = Path(self.access_token_path)
            if token_path.exists():
                with open(token_path, 'r') as f:
                    token_data = json.load(f)
                    self.access_token = token_data.get('access_token', '')
        except Exception as e:
            print(f"Could not load LinkedIn access token: {str(e)}")

    def _save_access_token(self):
        """Save access token to file."""
        try:
            token_path = Path(self.access_token_path)
            token_path.parent.mkdir(parents=True, exist_ok=True)

            with open(token_path, 'w') as f:
                json.dump({'access_token': self.access_token}, f)
        except Exception as e:
            print(f"Could not save LinkedIn access token: {str(e)}")

    def _perform_watch(self) -> WatchResult:
        """
        Perform a single watch operation to check for new LinkedIn activities.

        Returns:
            WatchResult containing success status, items found, and metadata
        """
        try:
            if not self.access_token:
                return WatchResult(
                    success=False,
                    items=[],
                    message="No LinkedIn access token available"
                )

            # Get new activities based on configured feed types
            all_activities = []
            for feed_type in self.feed_types:
                activities = self._get_feed_activities(feed_type)
                all_activities.extend(activities)

            # Convert activities to items
            items = []
            for activity in all_activities:
                item = self._convert_activity_to_item(activity)
                if item:
                    items.append(item)

            return WatchResult(
                success=True,
                items=items,
                message=f"Found {len(items)} new LinkedIn activities",
                metadata={'activities_found': len(all_activities), 'items_created': len(items)}
            )

        except Exception as e:
            return WatchResult(
                success=False,
                items=[],
                message=f"Error watching LinkedIn: {str(e)}"
            )

    def _get_feed_activities(self, feed_type: str) -> List[Dict[str, Any]]:
        """
        Get activities from LinkedIn feed based on type.

        Args:
            feed_type: Type of feed to get ('network', 'mentions', 'posts')

        Returns:
            List of activity objects
        """
        if not self.access_token:
            return []

        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }

        activities = []

        try:
            if feed_type == 'network':
                # Get network updates (connections' posts, etc.)
                url = f"{self.api_base_url}/networkUpdatesV2"

                # Calculate time frame
                since_time = int((datetime.now() - timedelta(days=self.days_back)).timestamp() * 1000)

                params = {
                    'q': 'share',
                    'sharesPerNetworkUpdate': 'true',
                    'start': '0',
                    'count': '10'  # Limit to 10 updates
                }

                response = requests.get(url, headers=headers, params=params)

                if response.status_code == 200:
                    data = response.json()
                    elements = data.get('elements', [])

                    for element in elements:
                        # Process share content from network updates
                        if 'activity' in element:
                            activity = self._extract_share_from_network_update(element['activity'])
                            if activity:
                                activities.append(activity)

            elif feed_type == 'mentions':
                # Get mentions of the user
                # Note: This is a simplified approach; actual implementation would vary
                # based on specific LinkedIn API capabilities
                pass

            elif feed_type == 'posts':
                # Get user's own posts or specific company pages
                # This would require different API endpoints
                pass

            return activities

        except requests.exceptions.RequestException as e:
            print(f"Error fetching LinkedIn {feed_type} feed: {str(e)}")
            return []
        except Exception as e:
            print(f"Unexpected error fetching LinkedIn {feed_type} feed: {str(e)}")
            return []

    def _extract_share_from_network_update(self, activity_id: str) -> Optional[Dict[str, Any]]:
        """
        Extract share content from a network update activity.

        Args:
            activity_id: ID of the activity to extract

        Returns:
            Activity object or None if extraction fails
        """
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }

        # Simplified extraction - in practice, this would use the specific activity ID
        # to get detailed information from LinkedIn API
        try:
            # For demonstration purposes, returning a mock activity
            # Actual implementation would make API call with activity_id
            return {
                'id': activity_id,
                'type': 'share',
                'author': 'Sample Author',
                'title': 'Sample LinkedIn Post',
                'content': 'This is a sample LinkedIn post content that would be extracted from the API.',
                'timestamp': datetime.now().isoformat(),
                'url': 'https://linkedin.com/sample-post',
                'activity_type': 'NETWORK_UPDATE'
            }
        except Exception as e:
            print(f"Error extracting share from network update: {str(e)}")
            return None

    def _convert_activity_to_item(self, activity: Dict[str, Any]) -> Optional[Item]:
        """
        Convert a LinkedIn activity to an Item.

        Args:
            activity: LinkedIn activity object

        Returns:
            Item object or None if conversion fails
        """
        try:
            # Create content string
            content_parts = []

            if activity.get('title'):
                content_parts.append(f"Title: {activity['title']}")

            if activity.get('author'):
                content_parts.append(f"Author: {activity['author']}")

            if activity.get('content'):
                content_parts.append(f"Content: {activity['content']}")

            if activity.get('url'):
                content_parts.append(f"URL: {activity['url']}")

            content = "\n\n".join(content_parts)

            # Create metadata
            metadata = {
                'linkedin_id': activity.get('id', ''),
                'linkedin_type': activity.get('type', ''),
                'linkedin_timestamp': activity.get('timestamp', ''),
                'linkedin_url': activity.get('url', ''),
                'linkedin_activity_type': activity.get('activity_type', ''),
                'source_type': 'linkedin'
            }

            # Create item
            item = Item(
                content=content,
                source=f"linkedin:{activity.get('id', 'unknown')}",
                metadata=metadata,
                tags=['linkedin', 'social_media', 'business']
            )

            # Add author as a tag if available
            author = activity.get('author')
            if author:
                item.tags.append(author.replace(' ', '_').lower())

            return item

        except Exception as e:
            print(f"Error converting LinkedIn activity to item: {str(e)}")
            return None

    def authenticate_manual(self, access_token: str):
        """
        Manually set the access token.

        Args:
            access_token: LinkedIn API access token
        """
        self.access_token = access_token
        self._save_access_token()
        print("LinkedIn access token set manually and saved.")

    def get_auth_url(self) -> str:
        """
        Generate LinkedIn OAuth authorization URL.

        Returns:
            Authorization URL string
        """
        # This would be the actual OAuth URL for LinkedIn
        # In practice, you would construct this with your app's client ID
        # and redirect URI

        # Note: This is a placeholder - actual implementation would require
        # LinkedIn app registration and proper OAuth flow
        return (
            "https://www.linkedin.com/oauth/v2/authorization?"
            "&response_type=code"
            "&client_id=YOUR_CLIENT_ID"  # Replace with actual client ID
            "&redirect_uri=YOUR_REDIRECT_URI"  # Replace with actual redirect URI
            "&scope=r_liteprofile%20r_emailaddress%20w_member_social"
        )


# Example usage:
if __name__ == "__main__":
    from ..vault_manager import VaultManager

    # Create a vault manager instance
    vault = VaultManager(Path("./vault"))

    # Example configuration
    config = {
        'access_token': '',  # Leave empty to load from file
        'access_token_path': './config/linkedin_token.json',
        'poll_interval': 300,  # Check every 5 minutes
        'days_back': 1,
        'feed_types': ['network']  # Watch network updates
    }

    # Create the LinkedIn watcher
    watcher = LinkedInWatcher(vault, config)

    print("LinkedIn watcher initialized.")
    print("To use this watcher, you need to:")
    print("1. Register an application with LinkedIn API")
    print("2. Obtain an access token through OAuth")
    print("3. Set the access token using authenticate_manual() method")

    print("\nAuthentication URL (replace placeholders):")
    print(watcher.get_auth_url())

    # Example of how to manually set token (after obtaining through OAuth flow):
    # watcher.authenticate_manual('ACTUAL_ACCESS_TOKEN_HERE')

    # Test a single watch operation (will fail without valid token)
    result = watcher.watch_once()
    print(f"\nWatch result: {result.message}")
    print(f"Items found: {len(result.items)}")