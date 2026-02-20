"""
Twitter/X watcher — polls for new mentions and timeline activity.
Deposits items into vault/Inbox/ with source: twitter.
"""

from datetime import datetime
from typing import Any, Dict, List
from pathlib import Path

from .base_watcher import BaseWatcher, WatchResult
from ..models import Item
from ..vault_manager import VaultManager


class TwitterWatcher(BaseWatcher):
    """
    Watcher that monitors Twitter/X for new mentions and activity.
    Uses the TwitterConnector MCP for API calls.
    Supports mock mode when no credentials are configured.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any]):
        super().__init__("TwitterWatcher", vault_manager, config)

        from ..mcp.twitter_connector import TwitterConnector
        self.connector = TwitterConnector(config)

        self.user_id = config.get("user_id", "mock_user")
        self.search_keywords = config.get("search_keywords", [])
        self._seen_ids: set = set()

    def _perform_watch(self) -> WatchResult:
        """Poll Twitter for new mentions and keyword matches."""
        try:
            new_items: List[Item] = []

            # Watch mentions
            mentions = self.connector.get_mentions(self.user_id, limit=10)
            for mention in mentions:
                mention_id = mention.get("id", "")
                if mention_id not in self._seen_ids:
                    self._seen_ids.add(mention_id)
                    item = self._convert_tweet_to_item(mention, tweet_type="mention")
                    if item:
                        new_items.append(item)

            # Watch keyword searches
            for keyword in self.search_keywords:
                tweets = self.connector.search_recent_tweets(keyword, limit=5)
                for tweet in tweets:
                    tweet_id = tweet.get("id", "")
                    if tweet_id not in self._seen_ids:
                        self._seen_ids.add(tweet_id)
                        item = self._convert_tweet_to_item(tweet, tweet_type=f"keyword:{keyword}")
                        if item:
                            new_items.append(item)

            return WatchResult(
                success=True,
                items=new_items,
                message=f"Found {len(new_items)} new Twitter/X items",
                metadata={
                    "mentions_checked": len(mentions),
                    "keywords_searched": len(self.search_keywords),
                    "new_items": len(new_items),
                },
            )

        except Exception as e:
            return WatchResult(
                success=False,
                items=[],
                message=f"TwitterWatcher error: {str(e)}",
            )

    def _convert_tweet_to_item(self, tweet: Dict[str, Any], tweet_type: str = "tweet"):
        """Convert a tweet dict to a vault Item."""
        try:
            tweet_id = tweet.get("id", "unknown")
            text = tweet.get("text", "No text")
            created_at = tweet.get("created_at", datetime.now().isoformat())
            author_id = tweet.get("author_id", "unknown")
            metrics = tweet.get("public_metrics", {})

            content = (
                f"Platform: Twitter/X\n"
                f"Type: {tweet_type}\n"
                f"Tweet ID: {tweet_id}\n"
                f"Author: {author_id}\n"
                f"Created: {created_at}\n"
                f"Likes: {metrics.get('like_count', 0)} | "
                f"Retweets: {metrics.get('retweet_count', 0)} | "
                f"Replies: {metrics.get('reply_count', 0)}\n\n"
                f"{text}"
            )

            return Item(
                content=content,
                source=f"twitter:{tweet_id}",
                metadata={
                    "twitter_tweet_id": tweet_id,
                    "tweet_type": tweet_type,
                    "author_id": author_id,
                    "created_at": created_at,
                    "metrics": metrics,
                    "source_type": "twitter",
                    "mock": tweet.get("mock", False),
                },
                tags=["twitter", "social_media", "business"],
            )
        except Exception as e:
            print(f"[TwitterWatcher] Error converting tweet: {e}")
            return None


if __name__ == "__main__":
    vault = VaultManager(Path("./vault"))
    config = {
        "bearer_token": "",
        "mock_mode": True,
        "poll_interval": 300,
        "user_id": "mock_user",
        "search_keywords": ["AI assistant", "business automation"],
    }
    watcher = TwitterWatcher(vault, config)
    result = watcher.watch_once()
    print(f"Result: {result.message} | Items: {len(result.items)}")
