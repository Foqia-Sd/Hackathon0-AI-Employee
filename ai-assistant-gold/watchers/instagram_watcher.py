"""
Instagram watcher — polls Instagram Business account for new media and mentions.
Deposits items into vault/Inbox/ with source: instagram.
"""

import sys
from datetime import datetime
from typing import Any, Dict, List
from pathlib import Path

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from watchers.base_watcher import BaseWatcher, WatchResult
from vault_manager import VaultManager
from models import Item


class InstagramWatcher(BaseWatcher):
    """
    Watcher that monitors an Instagram Business account for new media and activity.
    Uses the InstagramConnector MCP for API calls.
    Supports mock mode when no credentials are configured.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any]):
        super().__init__("InstagramWatcher", vault_manager, config)

        from mcp.instagram_connector import InstagramConnector
        self.connector = InstagramConnector(config)

        # Track seen media IDs to avoid duplicates
        self._seen_ids: set = set()

    def _perform_watch(self) -> WatchResult:
        """Poll Instagram for new media posts."""
        try:
            media_list = self.connector.get_recent_media(limit=10)
            new_items: List[Item] = []

            for media in media_list:
                media_id = media.get("id", "")
                if media_id in self._seen_ids:
                    continue

                self._seen_ids.add(media_id)
                item = self._convert_media_to_item(media)
                if item:
                    new_items.append(item)

            return WatchResult(
                success=True,
                items=new_items,
                message=f"Found {len(new_items)} new Instagram posts",
                metadata={"media_checked": len(media_list), "new_items": len(new_items)},
            )

        except Exception as e:
            return WatchResult(
                success=False,
                items=[],
                message=f"InstagramWatcher error: {str(e)}",
            )

    def _convert_media_to_item(self, media: Dict[str, Any]):
        """Convert an Instagram media dict to a vault Item."""
        try:
            caption = media.get("caption", "No caption")
            media_id = media.get("id", "unknown")
            media_type = media.get("media_type", "IMAGE")
            timestamp = media.get("timestamp", datetime.now().isoformat())
            likes = media.get("like_count", 0)
            comments = media.get("comments_count", 0)

            content = (
                f"Platform: Instagram\n"
                f"Media ID: {media_id}\n"
                f"Type: {media_type}\n"
                f"Posted: {timestamp}\n"
                f"Likes: {likes} | Comments: {comments}\n\n"
                f"{caption}"
            )

            return Item(
                content=content,
                source=f"instagram:{media_id}",
                metadata={
                    "instagram_media_id": str(media_id),
                    "media_type": str(media_type),
                    "timestamp": str(timestamp),
                    "likes": str(likes),
                    "comments": str(comments),
                    "source_type": "instagram",
                    "mock": str(media.get("mock", False)),
                },
                tags=["instagram", "social_media", "business"],
            )
        except Exception as e:
            print(f"[InstagramWatcher] Error converting media: {e}")
            return None


if __name__ == "__main__":
    vault = VaultManager(Path("./vault"))
    config = {"access_token": "", "instagram_account_id": "", "mock_mode": True, "poll_interval": 300}
    watcher = InstagramWatcher(vault, config)
    result = watcher.watch_once()
    print(f"Result: {result.message} | Items: {len(result.items)}")
