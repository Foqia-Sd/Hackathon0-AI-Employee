"""
Facebook MCP Connector — posts to Facebook Pages and reads page insights.
Uses Facebook Graph API v19+. Falls back to mock mode without credentials.
"""

import json
import urllib.request
import urllib.error
from datetime import datetime
from typing import Any, Dict, List, Optional


class FacebookConnector:
    """
    MCP connector for Facebook Graph API v19+.
    Supports posting to pages, reading insights, and fetching recent posts.
    Uses mock mode when no access token is configured.
    """

    GRAPH_API_BASE = "https://graph.facebook.com/v19.0"

    def __init__(self, config: Dict[str, Any]):
        self.page_access_token = config.get("page_access_token", "")
        self.page_id = config.get("page_id", "")
        self.mock_mode = config.get("mock_mode", True) or not self.page_access_token

    # ── Core API ─────────────────────────────────────────────────────────────

    def _api_get(self, endpoint: str, params: Dict = None) -> Dict:
        """Make a GET request to the Graph API."""
        if self.mock_mode:
            return {}
        query = f"access_token={self.page_access_token}"
        if params:
            query += "&" + "&".join(f"{k}={v}" for k, v in params.items())
        url = f"{self.GRAPH_API_BASE}/{endpoint}?{query}"
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as e:
            print(f"[FacebookConnector] API error: {e}")
            return {}

    def _api_post(self, endpoint: str, data: Dict) -> Dict:
        """Make a POST request to the Graph API."""
        if self.mock_mode:
            return self._mock_post(endpoint, data)
        data["access_token"] = self.page_access_token
        payload = json.dumps(data).encode("utf-8")
        url = f"{self.GRAPH_API_BASE}/{endpoint}"
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as e:
            print(f"[FacebookConnector] POST error: {e}")
            return {"error": str(e)}

    def _mock_post(self, endpoint: str, data: Dict) -> Dict:
        """Return mock response for posts."""
        return {
            "id": f"mock_post_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "message": data.get("message", ""),
            "created_time": datetime.now().isoformat(),
            "mock": True,
        }

    # ── Posting ──────────────────────────────────────────────────────────────

    def post_to_page(self, message: str, link: Optional[str] = None) -> Dict:
        """
        Post a message to the Facebook Page.

        Args:
            message: Text content of the post
            link: Optional URL to attach

        Returns:
            API response with post ID
        """
        data: Dict[str, Any] = {"message": message}
        if link:
            data["link"] = link

        endpoint = f"{self.page_id}/feed" if self.page_id else "me/feed"
        result = self._api_post(endpoint, data)

        return {
            "platform": "facebook",
            "post_id": result.get("id", "unknown"),
            "message": message,
            "posted_at": datetime.now().isoformat(),
            "mock": self.mock_mode,
            "success": "error" not in result,
        }

    # ── Reading ──────────────────────────────────────────────────────────────

    def get_recent_posts(self, limit: int = 10) -> List[Dict]:
        """Get recent posts from the page."""
        if self.mock_mode:
            return [
                {
                    "id": f"mock_{i}",
                    "message": f"Mock Facebook post #{i}",
                    "created_time": datetime.now().isoformat(),
                    "likes": {"summary": {"total_count": i * 5}},
                    "comments": {"summary": {"total_count": i}},
                    "mock": True,
                }
                for i in range(1, min(limit + 1, 4))
            ]

        endpoint = f"{self.page_id}/posts" if self.page_id else "me/posts"
        result = self._api_get(endpoint, {"fields": "id,message,created_time,likes.summary(true),comments.summary(true)", "limit": str(limit)})
        return result.get("data", [])

    def get_page_insights(self) -> Dict:
        """Get page-level engagement insights."""
        if self.mock_mode:
            return {
                "page_id": self.page_id or "mock_page",
                "followers": 1240,
                "page_views_week": 320,
                "post_reach_week": 4500,
                "engagement_rate": "3.2%",
                "mock": True,
            }

        result = self._api_get(
            f"{self.page_id}/insights",
            {"metric": "page_fans,page_views_total,page_post_engagements", "period": "week"},
        )
        return result

    # ── Summary ──────────────────────────────────────────────────────────────

    def generate_summary(self) -> str:
        """Generate a markdown summary of Facebook page activity."""
        posts = self.get_recent_posts(limit=5)
        insights = self.get_page_insights()
        now = datetime.now().strftime("%Y-%m-%d")
        mock_note = "\n> ⚠️ **Mock Mode** — Facebook API not connected.\n" if self.mock_mode else ""

        lines = [
            f"# Facebook Page Summary — {now}",
            "",
            mock_note,
            "## Page Insights",
            "",
            f"- **Followers**: {insights.get('followers', 'N/A')}",
            f"- **Weekly Page Views**: {insights.get('page_views_week', 'N/A')}",
            f"- **Weekly Post Reach**: {insights.get('post_reach_week', 'N/A')}",
            f"- **Engagement Rate**: {insights.get('engagement_rate', 'N/A')}",
            "",
            "## Recent Posts",
            "",
        ]

        for post in posts:
            msg = post.get("message", "")[:80] + "..." if len(post.get("message", "")) > 80 else post.get("message", "")
            likes = post.get("likes", {}).get("summary", {}).get("total_count", 0)
            comments = post.get("comments", {}).get("summary", {}).get("total_count", 0)
            lines.append(f"- **{post.get('created_time', 'N/A')}**: {msg} | 👍 {likes} | 💬 {comments}")

        lines += ["", "---", f"*Generated by Facebook Connector — {datetime.now().isoformat()}*"]
        return "\n".join(lines)


if __name__ == "__main__":
    config = {"page_access_token": "", "page_id": "", "mock_mode": True}
    connector = FacebookConnector(config)
    result = connector.post_to_page("Hello from the AI Assistant! 🤖 #AI #Business")
    print(json.dumps(result, indent=2))
    print(connector.generate_summary())
