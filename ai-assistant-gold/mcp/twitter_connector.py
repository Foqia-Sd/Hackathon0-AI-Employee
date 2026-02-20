"""
Twitter/X MCP Connector — posts tweets and reads mentions via Twitter API v2.
Falls back to mock mode without credentials.
"""

import json
import urllib.request
import urllib.error
import urllib.parse
import hmac
import hashlib
import base64
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional


class TwitterConnector:
    """
    MCP connector for Twitter/X API v2.
    Supports posting tweets, reading mentions, and getting analytics.
    Uses mock mode when no credentials are configured.

    Required credentials (Twitter Developer Portal):
    - api_key (Consumer Key)
    - api_secret (Consumer Secret)
    - access_token
    - access_token_secret
    - bearer_token (for read-only endpoints)
    """

    API_BASE = "https://api.twitter.com/2"

    def __init__(self, config: Dict[str, Any]):
        self.api_key = config.get("api_key", "")
        self.api_secret = config.get("api_secret", "")
        self.access_token = config.get("access_token", "")
        self.access_token_secret = config.get("access_token_secret", "")
        self.bearer_token = config.get("bearer_token", "")
        self.mock_mode = config.get("mock_mode", True) or not self.bearer_token

    # ── OAuth 1.0a Signing ───────────────────────────────────────────────────

    def _oauth1_header(self, method: str, url: str, params: Dict = None) -> str:
        """Generate OAuth 1.0a Authorization header for write operations."""
        oauth_params = {
            "oauth_consumer_key": self.api_key,
            "oauth_nonce": uuid.uuid4().hex,
            "oauth_signature_method": "HMAC-SHA1",
            "oauth_timestamp": str(int(time.time())),
            "oauth_token": self.access_token,
            "oauth_version": "1.0",
        }

        # Build signature base string
        all_params = {**oauth_params, **(params or {})}
        sorted_params = "&".join(
            f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(str(v), safe='')}"
            for k, v in sorted(all_params.items())
        )
        base_string = f"{method}&{urllib.parse.quote(url, safe='')}&{urllib.parse.quote(sorted_params, safe='')}"

        # Sign with HMAC-SHA1
        signing_key = f"{urllib.parse.quote(self.api_secret, safe='')}&{urllib.parse.quote(self.access_token_secret, safe='')}"
        signature = base64.b64encode(
            hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()
        ).decode()

        oauth_params["oauth_signature"] = signature
        header_parts = ", ".join(
            f'{urllib.parse.quote(k, safe="")}="{urllib.parse.quote(v, safe="")}"'
            for k, v in sorted(oauth_params.items())
        )
        return f"OAuth {header_parts}"

    # ── Core API ─────────────────────────────────────────────────────────────

    def _bearer_get(self, endpoint: str, params: Dict = None) -> Dict:
        """GET request using Bearer token (read-only)."""
        if self.mock_mode:
            return {}
        query = urllib.parse.urlencode(params or {})
        url = f"{self.API_BASE}/{endpoint}{'?' + query if query else ''}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.bearer_token}"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as e:
            print(f"[TwitterConnector] GET error: {e}")
            return {}

    def _oauth_post(self, endpoint: str, data: Dict) -> Dict:
        """POST request using OAuth 1.0a (write operations)."""
        if self.mock_mode:
            return self._mock_post(endpoint, data)
        url = f"{self.API_BASE}/{endpoint}"
        payload = json.dumps(data).encode("utf-8")
        auth_header = self._oauth1_header("POST", url)
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": auth_header,
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as e:
            print(f"[TwitterConnector] POST error: {e}")
            return {"error": str(e)}

    def _mock_post(self, endpoint: str, data: Dict) -> Dict:
        """Return mock tweet response."""
        return {
            "data": {
                "id": f"mock_tweet_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "text": data.get("text", ""),
                "created_at": datetime.now().isoformat(),
                "mock": True,
            }
        }

    # ── Posting ──────────────────────────────────────────────────────────────

    def post_tweet(self, text: str, reply_to_id: Optional[str] = None) -> Dict:
        """
        Post a tweet.

        Args:
            text: Tweet text (max 280 chars)
            reply_to_id: Optional tweet ID to reply to

        Returns:
            Result dict with tweet ID and status
        """
        data: Dict[str, Any] = {"text": text[:280]}
        if reply_to_id:
            data["reply"] = {"in_reply_to_tweet_id": reply_to_id}

        result = self._oauth_post("tweets", data)
        tweet_data = result.get("data", {})

        return {
            "platform": "twitter",
            "tweet_id": tweet_data.get("id", "unknown"),
            "text": text,
            "posted_at": datetime.now().isoformat(),
            "mock": self.mock_mode,
            "success": "id" in tweet_data,
        }

    # ── Reading ──────────────────────────────────────────────────────────────

    def get_mentions(self, user_id: str = "me", limit: int = 10) -> List[Dict]:
        """Get recent mentions of the authenticated user."""
        if self.mock_mode:
            return [
                {
                    "id": f"mock_mention_{i}",
                    "text": f"@YourBusiness Great work on your AI assistant! #{i}",
                    "author_id": f"user_{i}",
                    "created_at": datetime.now().isoformat(),
                    "mock": True,
                }
                for i in range(1, min(limit + 1, 4))
            ]

        result = self._bearer_get(
            f"users/{user_id}/mentions",
            {"max_results": str(min(limit, 100)), "tweet.fields": "created_at,author_id,public_metrics"},
        )
        return result.get("data", [])

    def get_user_tweets(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Get recent tweets from a user."""
        if self.mock_mode:
            return [
                {
                    "id": f"mock_tweet_{i}",
                    "text": f"Mock tweet #{i} from our business account 🤖 #AI",
                    "created_at": datetime.now().isoformat(),
                    "public_metrics": {"like_count": i * 3, "retweet_count": i, "reply_count": i},
                    "mock": True,
                }
                for i in range(1, min(limit + 1, 4))
            ]

        result = self._bearer_get(
            f"users/{user_id}/tweets",
            {"max_results": str(min(limit, 100)), "tweet.fields": "created_at,public_metrics"},
        )
        return result.get("data", [])

    def search_recent_tweets(self, query: str, limit: int = 10) -> List[Dict]:
        """Search for recent tweets matching a query."""
        if self.mock_mode:
            return [
                {
                    "id": f"mock_search_{i}",
                    "text": f"Mock search result #{i} for: {query}",
                    "created_at": datetime.now().isoformat(),
                    "mock": True,
                }
                for i in range(1, min(limit + 1, 3))
            ]

        result = self._bearer_get(
            "tweets/search/recent",
            {"query": query, "max_results": str(min(limit, 100)), "tweet.fields": "created_at,public_metrics,author_id"},
        )
        return result.get("data", [])

    # ── Summary ──────────────────────────────────────────────────────────────

    def generate_summary(self, user_id: str = "mock_user") -> str:
        """Generate a markdown summary of Twitter/X activity."""
        tweets = self.get_user_tweets(user_id, limit=5)
        mentions = self.get_mentions(user_id, limit=5)
        now = datetime.now().strftime("%Y-%m-%d")
        mock_note = "\n> ⚠️ **Mock Mode** — Twitter/X API not connected.\n" if self.mock_mode else ""

        lines = [
            f"# Twitter/X Activity Summary — {now}",
            "",
            mock_note,
            "## Recent Tweets",
            "",
        ]

        for tweet in tweets:
            text = tweet.get("text", "")[:80] + "..." if len(tweet.get("text", "")) > 80 else tweet.get("text", "")
            metrics = tweet.get("public_metrics", {})
            lines.append(
                f"- **{tweet.get('created_at', 'N/A')}**: {text} "
                f"| ❤️ {metrics.get('like_count', 0)} | 🔁 {metrics.get('retweet_count', 0)}"
            )

        lines += ["", "## Recent Mentions", ""]

        for mention in mentions:
            text = mention.get("text", "")[:80] + "..." if len(mention.get("text", "")) > 80 else mention.get("text", "")
            lines.append(f"- **{mention.get('created_at', 'N/A')}**: {text}")

        lines += ["", "---", f"*Generated by Twitter/X Connector — {datetime.now().isoformat()}*"]
        return "\n".join(lines)


if __name__ == "__main__":
    config = {
        "api_key": "",
        "api_secret": "",
        "access_token": "",
        "access_token_secret": "",
        "bearer_token": "",
        "mock_mode": True,
    }
    connector = TwitterConnector(config)
    result = connector.post_tweet("Hello from the AI Assistant! 🤖 #AI #Automation #Business")
    print(json.dumps(result, indent=2))
    print(connector.generate_summary())
