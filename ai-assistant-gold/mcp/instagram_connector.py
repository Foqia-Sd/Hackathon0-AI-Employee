"""
Instagram MCP Connector — posts to Instagram Business accounts via Facebook Graph API.
Requires a Facebook Business account linked to an Instagram Professional account.
Falls back to mock mode without credentials.
"""

import json
import urllib.request
import urllib.error
from datetime import datetime
from typing import Any, Dict, List, Optional


class InstagramConnector:
    """
    MCP connector for Instagram Graph API (via Facebook Business API).
    Supports creating media posts, reading recent media, and getting insights.
    Uses mock mode when no access token is configured.

    Note: Instagram Graph API requires:
    - A Facebook Business account
    - An Instagram Professional (Business or Creator) account
    - A Page Access Token with instagram_basic, instagram_content_publish scopes
    """

    GRAPH_API_BASE = "https://graph.facebook.com/v19.0"

    def __init__(self, config: Dict[str, Any]):
        self.access_token = config.get("access_token", "")
        self.instagram_account_id = config.get("instagram_account_id", "")
        self.mock_mode = config.get("mock_mode", True) or not self.access_token

    # ── Core API ─────────────────────────────────────────────────────────────

    def _api_get(self, endpoint: str, params: Dict = None) -> Dict:
        """GET request to Graph API."""
        if self.mock_mode:
            return {}
        query = f"access_token={self.access_token}"
        if params:
            query += "&" + "&".join(f"{k}={v}" for k, v in params.items())
        url = f"{self.GRAPH_API_BASE}/{endpoint}?{query}"
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as e:
            print(f"[InstagramConnector] API error: {e}")
            return {}

    def _api_post(self, endpoint: str, data: Dict) -> Dict:
        """POST request to Graph API."""
        if self.mock_mode:
            return self._mock_response(endpoint, data)
        data["access_token"] = self.access_token
        payload = json.dumps(data).encode("utf-8")
        url = f"{self.GRAPH_API_BASE}/{endpoint}"
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as e:
            print(f"[InstagramConnector] POST error: {e}")
            return {"error": str(e)}

    def _mock_response(self, endpoint: str, data: Dict) -> Dict:
        """Return mock response."""
        return {
            "id": f"mock_ig_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "caption": data.get("caption", ""),
            "created_time": datetime.now().isoformat(),
            "mock": True,
        }

    # ── Posting ──────────────────────────────────────────────────────────────

    def create_text_post(self, caption: str) -> Dict:
        """
        Create an Instagram text/caption-only post (carousel with no image).
        Note: Instagram requires at least one image for most post types.
        This creates a text update via the caption field on a simple post.

        Args:
            caption: Post caption text (max 2200 chars)

        Returns:
            Result dict with post ID and status
        """
        if self.mock_mode:
            return {
                "platform": "instagram",
                "post_id": f"mock_ig_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "caption": caption[:2200],
                "posted_at": datetime.now().isoformat(),
                "mock": True,
                "success": True,
                "note": "Mock mode — no real post created",
            }

        # Step 1: Create media container
        container_data = {
            "caption": caption[:2200],
            "media_type": "REELS",  # Text posts use REELS or IMAGE type
        }
        container = self._api_post(f"{self.instagram_account_id}/media", container_data)
        container_id = container.get("id")

        if not container_id:
            return {"success": False, "error": "Failed to create media container", "platform": "instagram"}

        # Step 2: Publish the container
        publish_result = self._api_post(
            f"{self.instagram_account_id}/media_publish",
            {"creation_id": container_id},
        )

        return {
            "platform": "instagram",
            "post_id": publish_result.get("id", "unknown"),
            "caption": caption,
            "posted_at": datetime.now().isoformat(),
            "mock": False,
            "success": "id" in publish_result,
        }

    def create_image_post(self, image_url: str, caption: str) -> Dict:
        """
        Create an Instagram image post.

        Args:
            image_url: Publicly accessible URL of the image
            caption: Post caption

        Returns:
            Result dict with post ID and status
        """
        if self.mock_mode:
            return {
                "platform": "instagram",
                "post_id": f"mock_ig_img_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "image_url": image_url,
                "caption": caption[:2200],
                "posted_at": datetime.now().isoformat(),
                "mock": True,
                "success": True,
            }

        # Step 1: Create media container with image
        container = self._api_post(
            f"{self.instagram_account_id}/media",
            {"image_url": image_url, "caption": caption[:2200]},
        )
        container_id = container.get("id")
        if not container_id:
            return {"success": False, "error": "Failed to create image container", "platform": "instagram"}

        # Step 2: Publish
        publish_result = self._api_post(
            f"{self.instagram_account_id}/media_publish",
            {"creation_id": container_id},
        )
        return {
            "platform": "instagram",
            "post_id": publish_result.get("id", "unknown"),
            "caption": caption,
            "posted_at": datetime.now().isoformat(),
            "mock": False,
            "success": "id" in publish_result,
        }

    # ── Reading ──────────────────────────────────────────────────────────────

    def get_recent_media(self, limit: int = 10) -> List[Dict]:
        """Get recent media posts from the Instagram account."""
        if self.mock_mode:
            return [
                {
                    "id": f"mock_media_{i}",
                    "caption": f"Mock Instagram post #{i} — AI-generated content 🤖",
                    "media_type": "IMAGE",
                    "timestamp": datetime.now().isoformat(),
                    "like_count": i * 12,
                    "comments_count": i * 2,
                    "mock": True,
                }
                for i in range(1, min(limit + 1, 4))
            ]

        result = self._api_get(
            f"{self.instagram_account_id}/media",
            {"fields": "id,caption,media_type,timestamp,like_count,comments_count", "limit": str(limit)},
        )
        return result.get("data", [])

    def get_account_insights(self) -> Dict:
        """Get account-level insights."""
        if self.mock_mode:
            return {
                "account_id": self.instagram_account_id or "mock_account",
                "followers_count": 2340,
                "media_count": 87,
                "weekly_reach": 5600,
                "weekly_impressions": 12400,
                "profile_views_week": 890,
                "mock": True,
            }

        result = self._api_get(
            f"{self.instagram_account_id}/insights",
            {"metric": "reach,impressions,profile_views", "period": "week"},
        )
        return result

    # ── Summary ──────────────────────────────────────────────────────────────

    def generate_summary(self) -> str:
        """Generate a markdown summary of Instagram account activity."""
        media = self.get_recent_media(limit=5)
        insights = self.get_account_insights()
        now = datetime.now().strftime("%Y-%m-%d")
        mock_note = "\n> ⚠️ **Mock Mode** — Instagram API not connected.\n" if self.mock_mode else ""

        lines = [
            f"# Instagram Account Summary — {now}",
            "",
            mock_note,
            "## Account Insights",
            "",
            f"- **Followers**: {insights.get('followers_count', 'N/A')}",
            f"- **Total Posts**: {insights.get('media_count', 'N/A')}",
            f"- **Weekly Reach**: {insights.get('weekly_reach', 'N/A')}",
            f"- **Weekly Impressions**: {insights.get('weekly_impressions', 'N/A')}",
            f"- **Profile Views (Week)**: {insights.get('profile_views_week', 'N/A')}",
            "",
            "## Recent Posts",
            "",
        ]

        for post in media:
            caption = post.get("caption", "")[:80] + "..." if len(post.get("caption", "")) > 80 else post.get("caption", "")
            lines.append(
                f"- **{post.get('timestamp', 'N/A')}** [{post.get('media_type', '')}]: {caption} "
                f"| ❤️ {post.get('like_count', 0)} | 💬 {post.get('comments_count', 0)}"
            )

        lines += ["", "---", f"*Generated by Instagram Connector — {datetime.now().isoformat()}*"]
        return "\n".join(lines)


if __name__ == "__main__":
    config = {"access_token": "", "instagram_account_id": "", "mock_mode": True}
    connector = InstagramConnector(config)
    result = connector.create_text_post("Exciting news from our AI assistant! 🚀 #AI #Automation #Business")
    print(json.dumps(result, indent=2))
    print(connector.generate_summary())
