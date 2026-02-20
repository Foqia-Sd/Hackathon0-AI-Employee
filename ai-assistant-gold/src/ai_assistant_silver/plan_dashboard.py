"""
Plan Dashboard generator for visualizing plan progress and status
"""

from pathlib import Path
from datetime import datetime
from typing import List, Optional
from .skills.plan_generator import PlanGeneratorSkill
from .vault_manager import VaultManager
from .models.plan import PlanStatus


class PlanDashboard:
    """
    Generates a dashboard showing all plans with progress visualization.
    Supports both inline and separate dashboard file.
    """

    def __init__(self, vault_manager: VaultManager, dashboard_path: Path):
        self.vault_mgr = vault_manager
        self.dashboard_path = dashboard_path
        self.plan_gen = PlanGeneratorSkill(vault_manager)

    def generate_plan_dashboard(self) -> str:
        """
        Generate plan dashboard markdown content.

        Returns:
            Markdown string with plan visualization
        """
        plans = self.plan_gen.list_plans()

        if not plans:
            return "## Plans\n\nNo plans currently exist.\n"

        # Group plans by status
        plans_by_status = {}
        for plan in plans:
            status = plan.status.value
            if status not in plans_by_status:
                plans_by_status[status] = []
            plans_by_status[status].append(plan)

        # Build markdown
        lines = [
            "## Plans Dashboard",
            "",
            f"**Last Updated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        # Add summary stats
        total_plans = len(plans)
        draft_count = len(plans_by_status.get('draft', []))
        approved_count = len(plans_by_status.get('approved', []))
        in_progress_count = len(plans_by_status.get('in_progress', []))
        completed_count = len(plans_by_status.get('completed', []))

        lines.extend([
            "### Summary",
            "",
            f"- **Total Plans**: {total_plans}",
            f"- **Draft**: {draft_count}",
            f"- **Approved**: {approved_count}",
            f"- **In Progress**: {in_progress_count}",
            f"- **Completed**: {completed_count}",
            "",
        ])

        # Add progress chart (text-based)
        lines.extend([
            "### Overall Progress",
            ""
        ])

        total_steps = sum(len(p.steps) for p in plans)
        completed_steps = sum(
            sum(1 for s in p.steps if s.status.value == "completed")
            for p in plans
        )

        if total_steps > 0:
            progress_pct = (completed_steps / total_steps) * 100
            progress_bar = self._generate_progress_bar(progress_pct)
            lines.append(f"{progress_bar} {progress_pct:.1f}% ({completed_steps}/{total_steps} steps)")
        else:
            lines.append("No steps defined yet.")

        lines.append("")

        # Add plans by status
        status_order = ['in_progress', 'approved', 'draft', 'completed', 'failed', 'cancelled']

        for status in status_order:
            if status in plans_by_status:
                status_plans = plans_by_status[status]
                lines.append(f"### {status.replace('_', ' ').title()} ({len(status_plans)})")
                lines.append("")

                for plan in sorted(status_plans, key=lambda p: p.created_at, reverse=True):
                    lines.append(self._format_plan_entry(plan))

                lines.append("")

        return "\n".join(lines)

    def save_plan_dashboard_section(self, full_dashboard_content: str) -> str:
        """
        Update the main dashboard with plan section.

        Args:
            full_dashboard_content: Full dashboard content to update

        Returns:
            Updated dashboard content with plan section
        """
        plan_section = self.generate_plan_dashboard()

        # Check if plan section already exists
        if "## Plans Dashboard" in full_dashboard_content:
            # Replace existing section
            parts = full_dashboard_content.split("## Plans Dashboard")
            before = parts[0]

            # Find the end of the existing plan section (next ## or end of file)
            if len(parts) > 1:
                after_plan = parts[1]
                next_section = after_plan.find("\n##")
                if next_section != -1:
                    after = after_plan[next_section:]
                else:
                    after = ""
            else:
                after = ""

            return before + plan_section + after
        else:
            # Append plan section before the final footer if exists
            if "\n---\n" in full_dashboard_content:
                parts = full_dashboard_content.rsplit("\n---\n", 1)
                return parts[0] + "\n" + plan_section + "\n---\n" + parts[1]
            else:
                return full_dashboard_content + "\n" + plan_section

    def _format_plan_entry(self, plan) -> str:
        """
        Format a single plan entry for the dashboard.

        Args:
            plan: Plan object to format

        Returns:
            Formatted markdown string
        """
        lines = []

        # Title with ID link
        lines.append(f"#### [{plan.title}](#{plan.id})")
        lines.append("")

        # Goal
        lines.append(f"**Goal**: {plan.goal}")
        lines.append("")

        # Status and progress
        progress_bar = self._generate_progress_bar(plan.progress_percentage)
        lines.append(f"**Status**: {plan.status.value} | **Progress**: {progress_bar} {plan.progress_percentage:.0f}%")
        lines.append("")

        # Metadata
        lines.append(f"**Priority**: {plan.priority}/5 | **Steps**: {len(plan.steps)}")
        lines.append("")

        # Quick step summary (first 3 steps)
        completed_steps = sum(1 for s in plan.steps if s.status.value == "completed")
        lines.append(f"**Steps**: {completed_steps}/{len(plan.steps)} completed")

        if plan.steps:
            for step in plan.steps[:3]:
                status_icon = "✅" if step.status.value == "completed" else "⬜"
                lines.append(f"- {status_icon} {step.description[:60]}")

            if len(plan.steps) > 3:
                lines.append(f"- ... and {len(plan.steps) - 3} more steps")

        lines.append("")

        # Timestamp
        lines.append(f"*Created: {plan.created_at.strftime('%Y-%m-%d %H:%M')} | Updated: {plan.updated_at.strftime('%Y-%m-%d %H:%M')}*")
        lines.append("")

        return "\n".join(lines)

    def _generate_progress_bar(self, percentage: float, width: int = 20) -> str:
        """
        Generate a text-based progress bar.

        Args:
            percentage: Percentage (0-100)
            width: Width of the progress bar in characters

        Returns:
            Progress bar string
        """
        filled = int((percentage / 100) * width)
        empty = width - filled

        bar = "█" * filled + "░" * empty
        return f"[{bar}]"
