"""
Facebook watcher — polls Facebook Page for new comments, messages, and mentions.
Deposits items into vault/Inbox/ with source: facebook.
"""

from datetime import datetime
from typing import Any, Dict, List
from pathlib import Path

from .base_watcher import BaseWatcher, WatchResult
from ..models import Item
from ..vault_manager import VaultManager


class FacebookWatcher(BaseWatcher):
    """
    Watcher that monitors a Facebook Page for new activity.
    Uses the FacebookConnector MCP for API calls.
    Supports mock mode when no credentials are configured.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any]):
        super().__init__("FacebookWatcher", vault_manager, config)

        # Import connector lazily to avoid circular imports
        from ..mcp.facebook_connector import FacebookConnector
        self.connector = FacebookConnector(config)

        # Track seen post IDs to avoid duplicates
        self._seen_ids: set = set()

    def _perform_watch(self) -> WatchResult:
        """Poll Facebook for new posts and comments."""
        try:
            posts = self.connector.get_recent_posts(limit=10)
            new_items: List[Item] = []

            for post in posts:
                post_id = post.get("id", "")
                if post_id in self._seen_ids:
                    continue

                self._seen_ids.add(post_id)
                item = self._convert_post_to_item(post)
                if item:
                    new_items.append(item)

            return WatchResult(
                success=True,
                items=new_items,
                message=f"Found {len(new_items)} new Facebook posts",
                metadata={"posts_checked": len(posts), "new_items": len(new_items)},
            )

        except Exception as e:
            return WatchResult(
                success=False,
                items=[],
                message=f"FacebookWatcher error: {str(e)}",
            )

    def _convert_post_to_item(self, post: Dict[str, Any]):
        """Convert a Facebook post dict to a vault Item."""
        try:
            message = post.get("message", "No message")
            post_id = post.get("id", "unknown")
            created = post.get("created_time", datetime.now().isoformat())
            likes = post.get("likes", {}).get("summary", {}).get("total_count", 0)
            comments = post.get("comments", {}).get("summary", {}).get("total_count", 0)

            content = (
                f"Platform: Facebook\n"
                f"Post ID: {post_id}\n"
                f"Created: {created}\n"
                f"Likes: {likes} | Comments: {comments}\n\n"
                f"{message}"
            )

            return Item(
                content=content,
                source=f"facebook:{post_id}",
                metadata={
                    "facebook_post_id": post_id,
                    "created_time": created,
                    "likes": likes,
                    "comments": comments,
                    "source_type": "facebook",
                    "mock": post.get("mock", False),
                },
                tags=["facebook", "social_media", "business"],
            )
        except Exception as e:
            print(f"[FacebookWatcher] Error converting post: {e}")
            return None


if __name__ == "__main__":
    vault = VaultManager(Path("./vault"))
    config = {"page_access_token": "", "page_id": "", "mock_mode": True, "poll_interval": 300}
    watcher = FacebookWatcher(vault, config)
    result = watcher.watch_once()
    print(f"Result: {result.message} | Items: {len(result.items)}")
