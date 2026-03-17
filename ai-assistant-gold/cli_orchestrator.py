#!/usr/bin/env python3
"""
CLI Orchestrator for Gold-tier AI Assistant
Coordinates watchers, skills, and MCP connectors for end-to-end workflow.
Includes Gold Tier: Odoo accounting, social media, weekly audit, CEO briefing,
Ralph Wiggum autonomous loop, and error recovery.
"""

import argparse
import json
import sys
import time
from pathlib import Path
from datetime import datetime
from typing import Optional
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VaultManager:
    """Simple vault file manager"""

    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.inbox_dir = vault_path / "Inbox"
        self.needs_action_dir = vault_path / "Needs_Action"
        self.done_dir = vault_path / "Done"
        self.plans_dir = vault_path / "Plans"
        self.approvals_dir = vault_path / "Approvals"

    def ensure_dirs(self):
        """Ensure all vault directories exist"""
        for d in [self.inbox_dir, self.needs_action_dir, self.done_dir, self.plans_dir, self.approvals_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def get_inbox_items(self):
        """Get all items in Inbox"""
        if not self.inbox_dir.exists():
            return []
        return list(self.inbox_dir.glob("*"))

    def get_approval_status(self, item_name: str) -> Optional[str]:
        """Check if item has approval"""
        approval_file = self.approvals_dir / f"{item_name}.approval"
        if approval_file.exists():
            return approval_file.read_text().strip()
        return None

    def move_item(self, item_path: Path, target_dir: Path) -> bool:
        """Move item to target directory"""
        try:
            target_path = target_dir / item_path.name
            item_path.rename(target_path)
            logger.info(f"Moved {item_path.name} to {target_dir.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to move item: {e}")
            return False


class SkillRunner:
    """Simple skill executor"""

    def __init__(self, skills_dir: Path, vault: VaultManager):
        self.skills_dir = skills_dir
        self.vault = vault

    def process_inbox(self) -> bool:
        """Process inbox items"""
        logger.info("Processing inbox items...")
        inbox_items = self.vault.get_inbox_items()

        if not inbox_items:
            logger.info("No items in inbox")
            return True

        for item in inbox_items:
            if item.is_file():
                logger.info(f"Processing {item.name}")
                # Move to Needs_Action for review
                self.vault.move_item(item, self.vault.needs_action_dir)

        return True

    def classify_items(self) -> bool:
        """Classify items in Needs_Action"""
        logger.info("Classifying items...")
        items = list(self.vault.needs_action_dir.glob("*"))

        for item in items:
            if item.is_file():
                logger.info(f"Classified: {item.name}")

        return True

    def generate_plans(self) -> bool:
        """Generate execution plans for multi-step items"""
        logger.info("Generating plans...")
        items = list(self.vault.needs_action_dir.glob("*"))

        for item in items:
            plan_file = self.vault.plans_dir / f"{item.name}.plan.md"
            if not plan_file.exists():
                plan_content = f"""# Plan for {item.name}

## Steps
1. Review requirements
2. Gather resources
3. Execute task
4. Validate output

## Status
- [ ] Ready
- [ ] Approved
- [ ] Executed
"""
                plan_file.write_text(plan_content)
                logger.info(f"Generated plan: {plan_file.name}")

        return True

    def check_approvals(self) -> bool:
        """Check for required approvals"""
        logger.info("Checking approvals...")
        items = list(self.vault.needs_action_dir.glob("*"))

        for item in items:
            approval = self.vault.get_approval_status(item.name)
            if approval:
                logger.info(f"Approved: {item.name} - {approval}")
            else:
                logger.info(f"Pending approval: {item.name}")

        return True

    def execute_approved_items(self) -> bool:
        """Execute approved items via MCP"""
        logger.info("Executing approved items...")
        items = list(self.vault.needs_action_dir.glob("*"))

        for item in items:
            approval = self.vault.get_approval_status(item.name)
            if approval:
                logger.info(f"Executing {item.name}: {approval}")
                # Simulate MCP execution
                self.vault.move_item(item, self.vault.done_dir)

        return True

    def update_dashboard(self) -> bool:
        """Generate dashboard summary"""
        logger.info("Updating dashboard...")

        inbox_count = len(list(self.vault.inbox_dir.glob("*")))
        needs_action_count = len(list(self.vault.needs_action_dir.glob("*")))
        plans_count = len(list(self.vault.plans_dir.glob("*")))
        done_count = len(list(self.vault.done_dir.glob("*")))

        dashboard = f"""# Silver-tier AI Assistant Dashboard

**Last Updated**: {datetime.now().isoformat()}

## Status Summary
- **Inbox**: {inbox_count} items
- **Needs Action**: {needs_action_count} items
- **Plans**: {plans_count} items
- **Done**: {done_count} items

## Processing Pipeline
1. Watchers > Inbox
2. Inbox Processor > Needs_Action
3. Classifier > Categorized
4. Plan Generator > Plans
5. Approval Checker > Gated
6. MCP Executor > Done
7. Dashboard Updated

## Recent Activity
- Inbox processing: OK
- Approval system: OK
- MCP integration: Standby (no external actions yet)

## Next Steps
1. Configure watchers (Gmail/LinkedIn)
2. Add external approval rules
3. Set polling interval
"""

        dashboard_path = self.vault.vault_path / "Dashboard.md"
        dashboard_path.write_text(dashboard, encoding='utf-8')
        logger.info(f"Dashboard updated: {dashboard_path}")

        return True


class WatcherRunner:
    """Simple watcher executor"""

    def __init__(self, watchers_dir: Path, vault: VaultManager):
        self.watchers_dir = watchers_dir
        self.vault = vault

    def run_watchers(self, test_mode: bool = False) -> bool:
        """Run configured watchers"""
        logger.info("Running watchers...")

        # Silver + Gold watchers
        watcher_files = [
            "gmail_watcher.py",
            "linkedin_watcher.py",
            "facebook_watcher.py",
            "instagram_watcher.py",
            "twitter_watcher.py",
            "odoo_watcher.py",
        ]

        for watcher in watcher_files:
            watcher_path = self.watchers_dir / watcher
            if watcher_path.exists():
                logger.info(f"Running {watcher}...")
                if test_mode:
                    # Create test file in Inbox
                    test_file = self.vault.inbox_dir / f"test_{watcher}.eml"
                    test_file.write_text(f"Test message from {watcher} at {datetime.now().isoformat()}")
                    logger.info(f"Created test file: {test_file.name}")

        return True


class Orchestrator:
    """Main orchestration engine"""

    def __init__(self, vault_path: Optional[Path] = None):
        if vault_path is None:
            vault_path = Path.cwd() / "vault"

        self.vault_path = vault_path
        self.vault = VaultManager(vault_path)
        self.skills = SkillRunner(Path.cwd() / "skills", self.vault)
        self.watchers = WatcherRunner(Path.cwd() / "watchers", self.vault)
        self.config = {}  # Gold Tier config (loaded from config/ if present)
        self._load_config()

    def _load_config(self):
        """Load Gold Tier config from config/ directory if present."""
        import json
        config_dir = Path.cwd() / "config"
        for name in ["odoo", "facebook", "instagram", "twitter", "linkedin"]:
            cfg_file = config_dir / f"{name}_config.json"
            if cfg_file.exists():
                try:
                    self.config[name] = json.loads(cfg_file.read_text())
                except Exception:
                    self.config[name] = {"mock_mode": True}
            else:
                self.config[name] = {"mock_mode": True}

    def _load_gold_skill(self, filename: str, class_name: str):
        """
        Load a Gold Tier skill class directly from its file using importlib,
        bypassing skills/__init__.py (which has relative imports that break
        when called from the root-level CLI).
        """
        import importlib.util
        skill_path = Path.cwd() / "skills" / filename
        spec = importlib.util.spec_from_file_location(filename.replace(".py", ""), skill_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return getattr(module, class_name)

    def process_inbox(self) -> bool:
        """Process inbox through pipeline"""
        logger.info("=" * 60)
        logger.info("STARTING INBOX PROCESSING PIPELINE")
        logger.info("=" * 60)

        self.vault.ensure_dirs()

        # Step 1: Process raw inbox items
        if not self.skills.process_inbox():
            logger.error("Inbox processing failed")
            return False

        # Step 2: Classify items
        if not self.skills.classify_items():
            logger.error("Classification failed")
            return False

        # Step 3: Generate plans
        if not self.skills.generate_plans():
            logger.error("Plan generation failed")
            return False

        # Step 4: Check approvals
        if not self.skills.check_approvals():
            logger.error("Approval check failed")
            return False

        # Step 5: Execute approved items
        if not self.skills.execute_approved_items():
            logger.error("Execution failed")
            return False

        # Step 6: Update dashboard
        if not self.skills.update_dashboard():
            logger.error("Dashboard update failed")
            return False

        logger.info("=" * 60)
        logger.info("INBOX PROCESSING COMPLETE")
        logger.info("=" * 60)

        return True

    def run_watchers(self, test_mode: bool = False) -> bool:
        """Run all watchers"""
        logger.info("=" * 60)
        logger.info("STARTING WATCHERS")
        logger.info("=" * 60)

        self.vault.ensure_dirs()

        if not self.watchers.run_watchers(test_mode=test_mode):
            logger.error("Watcher execution failed")
            return False

        logger.info("=" * 60)
        logger.info("WATCHERS COMPLETE")
        logger.info("=" * 60)

        return True

    def full_loop(self, test_mode: bool = False, poll_count: int = 1) -> bool:
        """Execute full loop: watchers → processing → dashboard"""
        logger.info("=" * 60)
        logger.info("STARTING FULL ORCHESTRATION LOOP")
        logger.info("=" * 60)

        for iteration in range(poll_count):
            logger.info(f"\n--- Iteration {iteration + 1}/{poll_count} ---")

            # Run watchers
            if not self.run_watchers(test_mode=test_mode):
                logger.error("Watcher phase failed")
                return False

            # Process inbox
            if not self.process_inbox():
                logger.error("Processing phase failed")
                return False

            if iteration < poll_count - 1:
                logger.info("Waiting for next poll cycle...")
                time.sleep(2)

        logger.info("=" * 60)
        logger.info("FULL ORCHESTRATION LOOP COMPLETE")
        logger.info("=" * 60)

        return True

    def show_status(self) -> None:
        """Display current vault status"""
        self.vault.ensure_dirs()

        logger.info("=" * 60)
        logger.info("VAULT STATUS")
        logger.info("=" * 60)

        logger.info(f"Inbox: {len(list(self.vault.inbox_dir.glob('*')))} items")
        logger.info(f"Needs Action: {len(list(self.vault.needs_action_dir.glob('*')))} items")
        logger.info(f"Plans: {len(list(self.vault.plans_dir.glob('*')))} items")
        logger.info(f"Done: {len(list(self.vault.done_dir.glob('*')))} items")

        # Gold Tier directories
        for gold_dir in ["Accounting", "Social_Media", "Audit_Reports", "CEO_Briefings"]:
            d = self.vault.vault_path / gold_dir
            if d.exists():
                logger.info(f"{gold_dir}: {len(list(d.glob('*')))} items")

        dashboard_path = self.vault.vault_path / "Dashboard.md"
        if dashboard_path.exists():
            logger.info(f"\nDashboard exists at: {dashboard_path}")

    # ── Gold Tier Commands ────────────────────────────────────────────────────

    def run_weekly_audit(self) -> bool:
        """Generate weekly business audit + CEO briefing."""
        logger.info("=" * 60)
        logger.info("RUNNING WEEKLY AUDIT")
        logger.info("=" * 60)
        self.vault.ensure_dirs()

        try:
            WeeklyAuditSkill = self._load_gold_skill("weekly_audit_skill.py", "WeeklyAuditSkill")
            CEOBriefingSkill = self._load_gold_skill("ceo_briefing_skill.py", "CEOBriefingSkill")

            audit_skill = WeeklyAuditSkill(self.vault, self.config)
            audit_path = audit_skill.generate_weekly_audit()
            logger.info(f"Audit saved: {audit_path}")

            briefing_skill = CEOBriefingSkill(self.vault, self.config)
            briefing_path = briefing_skill.generate_briefing(audit_path)
            logger.info(f"CEO Briefing saved: {briefing_path}")

            return True
        except Exception as e:
            logger.error(f"Weekly audit failed: {e}")
            return False

    def run_ceo_briefing(self) -> bool:
        """Generate CEO briefing from the latest audit report."""
        logger.info("Generating CEO briefing...")
        self.vault.ensure_dirs()

        try:
            CEOBriefingSkill = self._load_gold_skill("ceo_briefing_skill.py", "CEOBriefingSkill")
            skill = CEOBriefingSkill(self.vault, self.config)
            path = skill.generate_briefing()
            logger.info(f"CEO Briefing saved: {path}")
            return True
        except Exception as e:
            logger.error(f"CEO briefing failed: {e}")
            return False

    def run_ralph_loop(self, goal: str) -> bool:
        """Run the Ralph Wiggum autonomous loop for a given goal."""
        logger.info("=" * 60)
        logger.info(f"RALPH WIGGUM LOOP: {goal}")
        logger.info("=" * 60)
        self.vault.ensure_dirs()

        try:
            RalphWiggumLoop = self._load_gold_skill("ralph_wiggum_loop.py", "RalphWiggumLoop")
            loop = RalphWiggumLoop(self.vault, self.config)
            state = loop.run(goal, max_iterations=10)
            logger.info(f"Loop finished: {state.status} ({len(state.completed_steps)}/{len(state.plan)} steps)")
            return state.status in ("completed", "awaiting_approval")
        except Exception as e:
            logger.error(f"Ralph loop failed: {e}")
            return False

    def post_social(self, message: str) -> bool:
        """Post a message to all configured social media platforms."""
        logger.info(f"Posting to social media: {message[:60]}...")
        self.vault.ensure_dirs()

        try:
            SocialMediaSkill = self._load_gold_skill("social_media_skill.py", "SocialMediaSkill")
            skill = SocialMediaSkill(self.vault, self.config)
            results = skill.post_to_all_platforms(message)
            for platform, result in results.items():
                status = "✅" if result.get("success") else "❌"
                logger.info(f"  {status} {platform}: {result.get('post_id', result.get('tweet_id', 'N/A'))}")
            return True
        except Exception as e:
            logger.error(f"Social posting failed: {e}")
            return False

    def run_odoo_summary(self) -> bool:
        """Pull Odoo financial summary to vault."""
        logger.info("Pulling Odoo financial summary...")
        self.vault.ensure_dirs()

        try:
            OdooAccountingSkill = self._load_gold_skill("odoo_skill.py", "OdooAccountingSkill")
            skill = OdooAccountingSkill(self.vault, self.config.get("odoo", {"mock_mode": True}))
            path = skill.pull_financial_summary()
            logger.info(f"Financial summary saved: {path}")
            return True
        except Exception as e:
            logger.error(f"Odoo summary failed: {e}")
            return False

    def run_facebook_watcher(self, test_mode: bool = False) -> bool:
        """Run Facebook watcher to collect page activity."""
        logger.info("Running Facebook watcher...")
        self.vault.ensure_dirs()

        try:
            from watchers.facebook_watcher import FacebookWatcher
            watcher = FacebookWatcher(self.vault, self.config.get("facebook", {"mock_mode": True}))
            result = watcher.watch_once()
            logger.info(f"Facebook watcher result: {result.message}")
            logger.info(f"Items collected: {len(result.items)}")
            return result.success
        except Exception as e:
            logger.error(f"Facebook watcher failed: {e}")
            return False

    def run_odoo_watcher(self, test_mode: bool = False) -> bool:
        """Run Odoo watcher to collect accounting events."""
        logger.info("Running Odoo watcher...")
        self.vault.ensure_dirs()

        try:
            from watchers.odoo_watcher import OdooWatcher
            watcher = OdooWatcher(self.vault, self.config.get("odoo", {"mock_mode": True}))
            result = watcher.watch_once()
            logger.info(f"Odoo watcher result: {result.message}")
            logger.info(f"Items collected: {len(result.items)}")
            return result.success
        except Exception as e:
            logger.error(f"Odoo watcher failed: {e}")
            return False

    def run_all_gold_watchers(self, test_mode: bool = False) -> bool:
        """Run all Gold Tier watchers (Facebook, Odoo)."""
        logger.info("Running all Gold Tier watchers...")
        self.vault.ensure_dirs()

        results = []

        # Run Facebook watcher
        results.append(self.run_facebook_watcher(test_mode))

        # Run Odoo watcher
        results.append(self.run_odoo_watcher(test_mode))

        # Run Instagram watcher
        try:
            from watchers.instagram_watcher import InstagramWatcher
            watcher = InstagramWatcher(self.vault, self.config.get("instagram", {"mock_mode": True}))
            result = watcher.watch_once()
            logger.info(f"Instagram watcher result: {result.message}")
            results.append(result.success)
        except Exception as e:
            logger.error(f"Instagram watcher failed: {e}")
            results.append(False)

        # Run Twitter watcher
        try:
            from watchers.twitter_watcher import TwitterWatcher
            watcher = TwitterWatcher(self.vault, self.config.get("twitter", {"mock_mode": True}))
            result = watcher.watch_once()
            logger.info(f"Twitter watcher result: {result.message}")
            results.append(result.success)
        except Exception as e:
            logger.error(f"Twitter watcher failed: {e}")
            results.append(False)

        success_count = sum(results)
        logger.info(f"Gold Tier watchers complete: {success_count}/{len(results)} successful")
        return all(results)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Gold-tier AI Assistant CLI Orchestrator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli_orchestrator.py --process-inbox           Process inbox pipeline
  python cli_orchestrator.py --run-watchers --test      Run all watchers with test data
  python cli_orchestrator.py --full-loop --test         Full orchestration loop
  python cli_orchestrator.py --status                   Show vault status
  python cli_orchestrator.py --weekly-audit             Generate weekly audit + CEO briefing
  python cli_orchestrator.py --ceo-briefing             Generate CEO briefing only
  python cli_orchestrator.py --ralph-loop "Draft a LinkedIn post about our week"
  python cli_orchestrator.py --post-social "Hello from AI!"  Post to all platforms
  python cli_orchestrator.py --odoo-summary             Pull Odoo financial summary
  python cli_orchestrator.py --facebook-watcher         Run Facebook watcher
  python cli_orchestrator.py --odoo-watcher             Run Odoo watcher
  python cli_orchestrator.py --gold-watchers            Run all Gold Tier watchers
        """
    )

    parser.add_argument(
        "--process-inbox",
        action="store_true",
        help="Process inbox through skill pipeline"
    )
    parser.add_argument(
        "--run-watchers",
        action="store_true",
        help="Run watchers to collect new items"
    )
    parser.add_argument(
        "--full-loop",
        action="store_true",
        help="Execute full orchestration loop (watchers > processing > dashboard)"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show current vault status"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run in test mode (create dummy data)"
    )
    parser.add_argument(
        "--vault-path",
        type=Path,
        default=None,
        help="Path to vault directory (default: ./vault)"
    )
    parser.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of iterations for polling modes (default: 1)"
    )

    # ── Gold Tier Commands ────────────────────────────────────────────────────
    parser.add_argument(
        "--weekly-audit",
        action="store_true",
        help="Generate weekly business audit + CEO briefing"
    )
    parser.add_argument(
        "--ceo-briefing",
        action="store_true",
        help="Generate CEO briefing from latest audit report"
    )
    parser.add_argument(
        "--ralph-loop",
        type=str,
        metavar="GOAL",
        help="Run Ralph Wiggum autonomous loop with the given goal"
    )
    parser.add_argument(
        "--post-social",
        type=str,
        metavar="MESSAGE",
        help="Post a message to all configured social media platforms"
    )
    parser.add_argument(
        "--odoo-summary",
        action="store_true",
        help="Pull Odoo financial summary to vault/Accounting/"
    )
    parser.add_argument(
        "--facebook-watcher",
        action="store_true",
        help="Run Facebook watcher to collect page activity"
    )
    parser.add_argument(
        "--odoo-watcher",
        action="store_true",
        help="Run Odoo watcher to collect accounting events"
    )
    parser.add_argument(
        "--gold-watchers",
        action="store_true",
        help="Run all Gold Tier watchers (Facebook, Instagram, Twitter, Odoo)"
    )

    args = parser.parse_args()

    # Create orchestrator
    orchestrator = Orchestrator(vault_path=args.vault_path)

    # Execute requested command
    if args.status:
        orchestrator.show_status()
        return 0

    if args.process_inbox:
        success = orchestrator.process_inbox()
        return 0 if success else 1

    if args.run_watchers:
        success = orchestrator.run_watchers(test_mode=args.test)
        return 0 if success else 1

    if args.full_loop:
        success = orchestrator.full_loop(test_mode=args.test, poll_count=args.count)
        return 0 if success else 1

    # ── Gold Tier Commands ────────────────────────────────────────────────────
    if args.weekly_audit:
        success = orchestrator.run_weekly_audit()
        return 0 if success else 1

    if args.ceo_briefing:
        success = orchestrator.run_ceo_briefing()
        return 0 if success else 1

    if args.ralph_loop:
        success = orchestrator.run_ralph_loop(args.ralph_loop)
        return 0 if success else 1

    if args.post_social:
        success = orchestrator.post_social(args.post_social)
        return 0 if success else 1

    if args.odoo_summary:
        success = orchestrator.run_odoo_summary()
        return 0 if success else 1

    if args.facebook_watcher:
        success = orchestrator.run_facebook_watcher(test_mode=args.test)
        return 0 if success else 1

    if args.odoo_watcher:
        success = orchestrator.run_odoo_watcher(test_mode=args.test)
        return 0 if success else 1

    if args.gold_watchers:
        success = orchestrator.run_all_gold_watchers(test_mode=args.test)
        return 0 if success else 1

    # Default: show help
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
