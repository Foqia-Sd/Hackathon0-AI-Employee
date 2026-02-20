"""
Weekly Audit Skill — aggregates vault, accounting, and social media data
into a comprehensive weekly business audit report.
Saves to vault/Audit_Reports/.
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from vault_manager import VaultManager  # type: ignore
except ImportError:
    VaultManager = object  # type: ignore


class WeeklyAuditSkill:
    """
    Agent Skill for generating weekly business and accounting audits.
    Aggregates data from: vault stats, Odoo accounting, social media platforms,
    and the audit log. Produces a structured markdown report.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any] = None):
        self.vault_manager = vault_manager
        self.config = config or {}
        self.vault_path = Path(self.vault_manager.vault_path)

        # Ensure output directory exists
        self.audit_dir = self.vault_path / "Audit_Reports"
        self.audit_dir.mkdir(parents=True, exist_ok=True)

    def generate_weekly_audit(self) -> str:
        """
        Generate a full weekly audit report and save to vault.

        Returns:
            Path to the saved audit report file
        """
        now = datetime.now()
        week_start = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        week_end = now.strftime("%Y-%m-%d")

        sections = [
            f"# Weekly Business Audit — {week_end}",
            f"**Period**: {week_start} → {week_end}",
            f"**Generated**: {now.isoformat()}",
            "",
            "---",
            "",
        ]

        # 1. Vault activity
        sections += self._vault_activity_section()

        # 2. Accounting summary
        sections += self._accounting_section()

        # 3. Social media summary
        sections += self._social_media_section()

        # 4. Audit log summary
        sections += self._audit_log_section()

        # 5. Action items
        sections += self._action_items_section()

        report = "\n".join(sections)

        filename = f"weekly_audit_{week_end}.md"
        filepath = self.audit_dir / filename
        filepath.write_text(report, encoding="utf-8")

        print(f"[WeeklyAuditSkill] Audit report saved: {filepath}")
        return str(filepath)

    # ── Section Generators ───────────────────────────────────────────────────

    def _vault_activity_section(self) -> List[str]:
        """Count items in each vault folder."""
        folders = ["Inbox", "Needs_Action", "Done", "Plans", "Approvals"]
        lines = ["## 📁 Vault Activity", ""]

        total_items = 0
        for folder in folders:
            folder_path = self.vault_path / folder
            if folder_path.exists():
                count = len(list(folder_path.glob("*.md"))) + len(list(folder_path.glob("*.json")))
                total_items += count
                lines.append(f"- **/{folder}**: {count} items")
            else:
                lines.append(f"- **/{folder}**: (not found)")

        lines += ["", f"**Total vault items**: {total_items}", ""]
        return lines

    def _accounting_section(self) -> List[str]:
        """Pull accounting data from Odoo."""
        lines = ["## 💰 Accounting Summary (Odoo)", ""]

        try:
            from mcp.odoo_connector import OdooConnector  # type: ignore
            connector = OdooConnector(self.config.get("odoo", {"mock_mode": True}))
            connector.authenticate()
            summary = connector.get_financial_summary()

            mock_note = "> ⚠️ Mock data — Odoo not connected\n" if summary.get("mock_mode") else ""
            lines += [
                mock_note,
                f"- **Posted Invoices**: {summary['invoices']['posted_count']}",
                f"- **Total Revenue**: ${summary['invoices']['total_posted_revenue']:,.2f}",
                f"- **Draft Pipeline**: ${summary['invoices']['total_draft_value']:,.2f}",
                "",
                "### Account Balances",
                "",
            ]
            for acct in summary.get("accounts", []):
                lines.append(f"- {acct.get('name')} ({acct.get('code')}): ${acct.get('balance', 0):,.2f}")

        except Exception as e:
            lines.append(f"❌ Could not retrieve accounting data: {e}")

        lines.append("")
        return lines

    def _social_media_section(self) -> List[str]:
        """Summarize social media activity from saved post logs."""
        lines = ["## 📱 Social Media Activity", ""]

        post_log = self.vault_path / "Social_Media" / "post_log.md"
        if post_log.exists():
            content = post_log.read_text(encoding="utf-8")
            # Count posts in the last 7 days
            post_count = content.count("## 20")  # Each post entry starts with ## YYYY-MM-DD
            lines.append(f"- **Posts this week**: {post_count}")
        else:
            lines.append("- No social media posts recorded this week")

        # Check for platform summaries
        social_dir = self.vault_path / "Social_Media"
        if social_dir.exists():
            summaries = list(social_dir.glob("social_media_summary_*.md"))
            if summaries:
                latest = max(summaries, key=lambda p: p.stat().st_mtime)
                lines.append(f"- **Latest summary**: [{latest.name}]({latest})")

        lines.append("")
        return lines

    def _audit_log_section(self) -> List[str]:
        """Summarize the audit log for the past week."""
        lines = ["## 🔍 Audit Log Summary", ""]

        audit_log = self.vault_path / "Audit_Logs" / "audit.jsonl"
        if not audit_log.exists():
            lines.append("- No audit log found")
            lines.append("")
            return lines

        try:
            entries = []
            cutoff = datetime.now() - timedelta(days=7)
            with open(audit_log, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        entry = json.loads(line)
                        ts = datetime.fromisoformat(entry.get("timestamp", "2000-01-01"))
                        if ts >= cutoff:
                            entries.append(entry)

            success = sum(1 for e in entries if e.get("status") == "success")
            failed = sum(1 for e in entries if e.get("status") == "failed")

            lines += [
                f"- **Total actions (7 days)**: {len(entries)}",
                f"- **Successful**: {success}",
                f"- **Failed**: {failed}",
                f"- **Success rate**: {(success / len(entries) * 100):.1f}%" if entries else "- **Success rate**: N/A",
            ]

            # Top action types
            action_counts: Dict[str, int] = {}
            for e in entries:
                at = e.get("action_type", "unknown")
                action_counts[at] = action_counts.get(at, 0) + 1

            if action_counts:
                lines += ["", "**Top Actions:**"]
                for action, count in sorted(action_counts.items(), key=lambda x: -x[1])[:5]:
                    lines.append(f"  - {action}: {count}")

        except Exception as e:
            lines.append(f"❌ Could not parse audit log: {e}")

        lines.append("")
        return lines

    def _action_items_section(self) -> List[str]:
        """List items currently in Needs_Action."""
        lines = ["## ⚡ Pending Action Items", ""]

        needs_action_dir = self.vault_path / "Needs_Action"
        if needs_action_dir.exists():
            items = list(needs_action_dir.glob("*.md"))
            if items:
                for item_path in items[:10]:  # Show max 10
                    lines.append(f"- [ ] {item_path.stem}")
                if len(items) > 10:
                    lines.append(f"- ... and {len(items) - 10} more")
            else:
                lines.append("✅ No pending action items")
        else:
            lines.append("- /Needs_Action folder not found")

        lines += ["", "---", f"*Audit generated by WeeklyAuditSkill — {datetime.now().isoformat()}*"]
        return lines
