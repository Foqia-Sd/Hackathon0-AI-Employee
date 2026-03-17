"""
Facebook Watcher for Gold-tier AI Assistant
Monitors Facebook Page for new posts, comments, and engagement.
"""

import json
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from watchers.base_watcher import BaseWatcher, WatchResult
from vault_manager import VaultManager
from models import Item


class FacebookWatcher(BaseWatcher):
    """
    Facebook watcher that polls Facebook Graph API for page activity
    including new posts, comments, and engagement metrics.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any]):
        super().__init__("FacebookWatcher", vault_manager, config)

        # Facebook-specific configuration
        self.page_access_token = config.get('page_access_token', '')
        self.page_id = config.get('page_id', '')
        self.mock_mode = config.get('mock_mode', True) or not self.page_access_token
        self.poll_interval = config.get('poll_interval', 300)  # 5 minutes default
        self.hours_back = config.get('hours_back', 24)  # How many hours back to look

    def _perform_watch(self) -> WatchResult:
        """
        Perform a single watch operation to check for Facebook activity.

        Returns:
            WatchResult containing success status, items found, and metadata
        """
        try:
            # Import connector
            from mcp.facebook_connector import FacebookConnector
            connector = FacebookConnector({
                'page_access_token': self.page_access_token,
                'page_id': self.page_id,
                'mock_mode': self.mock_mode,
            })

            # Get recent posts
            recent_posts = connector.get_recent_posts(limit=10)

            # Get page insights
            insights = connector.get_page_insights()

            # Convert posts to items
            items = []
            for post in recent_posts:
                item = self._convert_post_to_item(post)
                if item:
                    items.append(item)

            # Create insights summary item
            if insights:
                insights_item = self._create_insights_item(insights)
                if insights_item:
                    items.append(insights_item)

            return WatchResult(
                success=True,
                items=items,
                message=f"Found {len(items)} Facebook items",
                metadata={
                    'posts_found': len(recent_posts),
                    'items_created': len(items),
                    'mock_mode': self.mock_mode,
                }
            )

        except Exception as e:
            return WatchResult(
                success=False,
                items=[],
                message=f"Error watching Facebook: {str(e)}",
                metadata={'error': str(e)}
            )

    def _convert_post_to_item(self, post: Dict[str, Any]) -> Optional[Item]:
        """
        Convert a Facebook post to an Item.

        Args:
            post: Facebook post data

        Returns:
            Item object or None if conversion fails
        """
        try:
            post_id = post.get('id', 'unknown')
            message = post.get('message', '')
            created_time = post.get('created_time', '')
            
            # Get engagement metrics
            likes = post.get('likes', {}).get('summary', {}).get('total_count', 0)
            comments = post.get('comments', {}).get('summary', {}).get('total_count', 0)

            # Create content
            content = f"Facebook Post\n\nMessage: {message}\n\nEngagement:\n- Likes: {likes}\n- Comments: {comments}"

            # Create metadata
            metadata = {
                'facebook_post_id': str(post_id),
                'facebook_created_time': str(created_time),
                'facebook_likes': str(likes),
                'facebook_comments': str(comments),
                'source_type': 'facebook',
                'post_type': 'status',
                'mock_mode': str(self.mock_mode),
            }

            # Create item
            item = Item(
                content=content,
                source=f"facebook:{post_id}",
                metadata=metadata,
                tags=['facebook', 'social_media', 'post']
            )

            return item

        except Exception as e:
            print(f"Error converting Facebook post to item: {str(e)}")
            return None

    def _create_insights_item(self, insights: Dict[str, Any]) -> Optional[Item]:
        """
        Create an Item from Facebook Page Insights.

        Args:
            insights: Facebook Page Insights data

        Returns:
            Item object or None if conversion fails
        """
        try:
            # Create content
            content = f"""Facebook Page Insights Summary

Metrics:
- Followers: {insights.get('followers', 'N/A')}
- Weekly Page Views: {insights.get('page_views_week', 'N/A')}
- Weekly Post Reach: {insights.get('post_reach_week', 'N/A')}
- Engagement Rate: {insights.get('engagement_rate', 'N/A')}
"""

            # Create metadata
            metadata = {
                'facebook_page_id': str(insights.get('page_id', self.page_id)),
                'source_type': 'facebook',
                'item_type': 'insights',
                'mock_mode': str(insights.get('mock', self.mock_mode)),
            }

            # Create item
            item = Item(
                content=content,
                source=f"facebook:insights:{datetime.now().isoformat()}",
                metadata=metadata,
                tags=['facebook', 'social_media', 'insights']
            )

            return item

        except Exception as e:
            print(f"Error creating insights item: {str(e)}")
            return None

    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the Facebook watcher.

        Returns:
            Dictionary with status information
        """
        status = super().get_status()
        status.update({
            'page_id': self.page_id,
            'mock_mode': self.mock_mode,
            'hours_back': self.hours_back,
        })
        return status


# Example usage and testing
if __name__ == "__main__":
    from ..vault_manager import VaultManager

    # Create a vault manager instance
    vault_path = Path("./vault")
    vault_mgr = VaultManager(vault_path)

    # Example configuration
    config = {
        'page_access_token': '',  # Set your Facebook Page Access Token
        'page_id': '',  # Set your Facebook Page ID
        'mock_mode': True,  # Set to False for real API calls
        'poll_interval': 300,  # Poll every 5 minutes
        'hours_back': 24,
    }

    # Create the Facebook watcher
    watcher = FacebookWatcher(vault_mgr, config)

    print("Facebook Watcher initialized.")
    print(f"Mock mode: {watcher.mock_mode}")
    print("To use this watcher in production:")
    print("1. Create a Facebook Business account")
    print("2. Generate a Page Access Token with required permissions")
    print("3. Set page_access_token and page_id in config")
    print("4. Set mock_mode to False")

    # Test a single watch operation
    result = watcher.watch_once()
    print(f"\nWatch result: {result.message}")
    print(f"Items found: {len(result.items)}")

    for item in result.items:
        print(f"  - {item.source}: {item.content[:100]}...")
