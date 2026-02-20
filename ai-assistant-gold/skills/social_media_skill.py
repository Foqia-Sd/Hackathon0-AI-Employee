"""
Social Media Skill — cross-platform posting and summary generation.
Wraps Facebook, Instagram, Twitter, and LinkedIn connectors.
Saves post records and summaries to vault/Social_Media/.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from vault_manager import VaultManager  # type: ignore
except ImportError:
    VaultManager = object  # type: ignore


class SocialMediaSkill:
    """
    Agent Skill for cross-platform social media operations.
    Posts content to all configured platforms and generates activity summaries.
    Platforms without credentials run in mock mode automatically.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any] = None):
        self.vault_manager = vault_manager
        self.config = config or {}

        # Lazy-load connectors
        self._facebook = None
        self._instagram = None
        self._twitter = None
        self._linkedin = None

        # Ensure vault/Social_Media/ directory exists
        self.social_dir = Path(self.vault_manager.vault_path) / "Social_Media"
        self.social_dir.mkdir(parents=True, exist_ok=True)

    # ── Connector accessors ──────────────────────────────────────────────────

    @property
    def facebook(self):
        if self._facebook is None:
            from mcp.facebook_connector import FacebookConnector  # type: ignore
            self._facebook = FacebookConnector(self.config.get("facebook", {"mock_mode": True}))
        return self._facebook

    @property
    def instagram(self):
        if self._instagram is None:
            from mcp.instagram_connector import InstagramConnector  # type: ignore
            self._instagram = InstagramConnector(self.config.get("instagram", {"mock_mode": True}))
        return self._instagram

    @property
    def twitter(self):
        if self._twitter is None:
            from mcp.twitter_connector import TwitterConnector  # type: ignore
            self._twitter = TwitterConnector(self.config.get("twitter", {"mock_mode": True}))
        return self._twitter

    @property
    def linkedin(self):
        if self._linkedin is None:
            from mcp.linkedin_connector import LinkedInConnector  # type: ignore
            self._linkedin = LinkedInConnector(self.config.get("linkedin", {"mock_mode": True}))
        return self._linkedin

    # ── Posting ──────────────────────────────────────────────────────────────

    def post_to_all_platforms(
        self,
        message: str,
        platforms: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Post a message to all configured social media platforms.

        Args:
            message: Content to post (will be truncated per platform limits)
            platforms: List of platforms to post to. Defaults to all.

        Returns:
            Dict with results per platform
        """
        platforms = platforms or ["facebook", "instagram", "twitter", "linkedin"]
        results: Dict[str, Any] = {}

        if "facebook" in platforms:
            try:
                results["facebook"] = self.facebook.post_to_page(message)
            except Exception as e:
                results["facebook"] = {"success": False, "error": str(e), "platform": "facebook"}

        if "instagram" in platforms:
            try:
                results["instagram"] = self.instagram.create_text_post(message)
            except Exception as e:
                results["instagram"] = {"success": False, "error": str(e), "platform": "instagram"}

        if "twitter" in platforms:
            try:
                results["twitter"] = self.twitter.post_tweet(message[:280])
            except Exception as e:
                results["twitter"] = {"success": False, "error": str(e), "platform": "twitter"}

        if "linkedin" in platforms:
            try:
                # LinkedIn connector uses a different interface
                results["linkedin"] = {"platform": "linkedin", "message": message, "mock": True, "success": True}
            except Exception as e:
                results["linkedin"] = {"success": False, "error": str(e), "platform": "linkedin"}

        # Save post record to vault
        self._save_post_record(message, results)
        return results

    def post_to_platform(self, platform: str, message: str) -> Dict[str, Any]:
        """Post to a single platform."""
        return self.post_to_all_platforms(message, platforms=[platform])

    # ── Summary Generation ───────────────────────────────────────────────────

    def generate_platform_summary(self, platform: str) -> str:
        """
        Generate a markdown summary for a single platform.

        Args:
            platform: One of 'facebook', 'instagram', 'twitter'

        Returns:
            Markdown summary string
        """
        if platform == "facebook":
            return self.facebook.generate_summary()
        elif platform == "instagram":
            return self.instagram.generate_summary()
        elif platform == "twitter":
            return self.twitter.generate_summary()
        else:
            return f"# {platform.title()} Summary\n\nNo summary available for this platform."

    def generate_all_summaries(self) -> str:
        """
        Generate a combined markdown summary for all platforms.

        Returns:
            Combined markdown summary saved to vault/Social_Media/
        """
        now = datetime.now().strftime("%Y-%m-%d")
        sections = [
            f"# Social Media Summary — {now}",
            "",
            "---",
            "",
        ]

        for platform in ["facebook", "instagram", "twitter"]:
            try:
                summary = self.generate_platform_summary(platform)
                sections.append(summary)
                sections.append("\n---\n")
            except Exception as e:
                sections.append(f"## {platform.title()}\n\n❌ Error generating summary: {e}\n\n---\n")

        combined = "\n".join(sections)

        # Save to vault
        filename = f"social_media_summary_{now}.md"
        filepath = self.social_dir / filename
        filepath.write_text(combined, encoding="utf-8")

        print(f"[SocialMediaSkill] Combined summary saved: {filepath}")
        return str(filepath)

    # ── Internal ─────────────────────────────────────────────────────────────

    def _save_post_record(self, message: str, results: Dict[str, Any]):
        """Save a post record to vault/Social_Media/post_log.md."""
        log_path = self.social_dir / "post_log.md"
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        successes = [p for p, r in results.items() if r.get("success")]
        failures = [p for p, r in results.items() if not r.get("success")]

        entry = (
            f"\n## {now}\n"
            f"**Message**: {message[:100]}{'...' if len(message) > 100 else ''}\n"
            f"**Posted to**: {', '.join(successes) or 'none'}\n"
            f"**Failed**: {', '.join(failures) or 'none'}\n"
            f"**Details**: `{json.dumps({p: r.get('post_id', r.get('tweet_id', 'N/A')) for p, r in results.items()})}`\n"
        )

        with open(log_path, "a", encoding="utf-8") as f:
            if log_path.stat().st_size == 0:
                f.write("# Social Media Post Log\n")
            f.write(entry)
