"""
Plan Generator Skill for documenting AI decision-making and planning
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from vault_manager import VaultManager

# Plan models fallback
try:
    from src.ai_assistant_silver.models.plan import Plan, PlanStep, PlanStatus, PlanStepStatus
except ImportError:
    # Define minimal fallback classes
    from dataclasses import dataclass
    from typing import List
    
    @dataclass
    class PlanStep:
        description: str
        status: str = "pending"
    
    @dataclass
    class Plan:
        goal: str
        description: str = ""
        steps: List[PlanStep] = None
        status: str = "draft"
        tags: List[str] = None
        
        def __post_init__(self):
            if self.steps is None:
                self.steps = []
            if self.tags is None:
                self.tags = []
    
    PlanStatus = str
    PlanStepStatus = str


class PlanGeneratorSkill:
    """
    Generates structured Plan objects and saves them to the vault with human-readable documentation.

    Plans are stored as:
    - Markdown (Plan.md) for human reading in Obsidian
    - JSON metadata (.json) for programmatic access
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault_manager = vault_manager
        self.plans_dir = self.vault_manager.directories['plans']

    def generate_plan(
        self,
        goal: str,
        description: str,
        steps: Optional[List[str]] = None,
        priority: int = 3,
        estimated_completion_days: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> Plan:
        """
        Generate a structured plan based on provided parameters.

        Args:
            goal: Main goal to achieve
            description: Detailed description of the plan
            steps: Optional list of step descriptions (auto-generated if not provided)
            priority: Priority level (1-5)
            estimated_completion_days: Estimated time to complete
            tags: Tags for categorization

        Returns:
            Plan object with generated steps and structure
        """
        # Create the plan object
        plan = Plan(
            title=goal[:100] if len(goal) > 100 else goal,
            description=description,
            goal=goal,
            priority=priority,
            estimated_completion_days=estimated_completion_days,
            tags=tags or []
        )

        # Generate or use provided steps
        step_descriptions = steps or self._generate_default_steps(goal, description)

        # Add steps to the plan
        for idx, step_desc in enumerate(step_descriptions):
            step = PlanStep(
                description=step_desc,
                estimated_duration_minutes=self._estimate_duration(step_desc),
                metadata={"order": str(idx + 1), "created_by": "ai_assistant"}
            )
            plan.add_step(step)

        return plan

    def save_plan_to_vault(self, plan: Plan, auto_approve: bool = False) -> str:
        """
        Save a plan to the vault as Markdown and JSON files.

        Args:
            plan: The Plan object to save
            auto_approve: If True, approve the plan before saving

        Returns:
            The filename of the saved plan
        """
        if auto_approve and plan.status == PlanStatus.DRAFT:
            plan.approve_plan()

        # Generate markdown content
        md_content = self._generate_markdown(plan)

        # Save markdown file
        md_filename = f"{plan.id}.md"
        md_path = self.plans_dir / md_filename
        md_path.write_text(md_content, encoding='utf-8')

        # Save JSON metadata
        json_filename = f"{plan.id}.json"
        json_path = self.plans_dir / json_filename
        json_data = plan.dict()
        json_path.write_text(json.dumps(json_data, default=str, indent=2), encoding='utf-8')

        return md_filename

    def load_plan_from_vault(self, plan_id: str) -> Optional[Plan]:
        """
        Load a plan from the vault JSON metadata.

        Args:
            plan_id: The ID of the plan to load

        Returns:
            The loaded Plan object or None if not found
        """
        json_path = self.plans_dir / f"{plan_id}.json"

        if not json_path.exists():
            return None

        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Reconstruct Plan object
            plan = Plan(**data)
            return plan
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error loading plan {plan_id}: {e}")
            return None

    def _generate_markdown(self, plan: Plan) -> str:
        """
        Generate human-readable markdown for a plan.

        Args:
            plan: The Plan object to convert to markdown

        Returns:
            Markdown string representation of the plan
        """
        # Calculate totals
        total_steps = len(plan.steps)
        completed_steps = sum(1 for s in plan.steps if s.status == PlanStepStatus.COMPLETED)
        total_minutes = sum(s.estimated_duration_minutes or 0 for s in plan.steps)

        md_lines = [
            f"# {plan.title}",
            "",
            f"**Goal**: {plan.goal}",
            "",
            f"## Overview",
            "",
            f"- **Status**: {plan.status.value.upper()}",
            f"- **Priority**: {plan.priority}/5",
            f"- **Progress**: {completed_steps}/{total_steps} steps completed ({plan.progress_percentage:.1f}%)",
            f"- **Estimated Duration**: {plan.estimated_completion_days or '?'} days (~{total_minutes} minutes)",
            f"- **Created**: {plan.created_at.isoformat()}",
            f"- **Last Updated**: {plan.updated_at.isoformat()}",
            "",
            "## Description",
            "",
            plan.description,
            "",
        ]

        # Add tags if present
        if plan.tags:
            md_lines.extend([
                "## Tags",
                "",
                ", ".join(f"`{tag}`" for tag in plan.tags),
                "",
            ])

        # Add steps
        md_lines.extend([
            "## Steps",
            ""
        ])

        for idx, step in enumerate(plan.steps, 1):
            status_icon = self._get_step_status_icon(step.status)
            duration_text = f" (~{step.estimated_duration_minutes}min)" if step.estimated_duration_minutes else ""

            md_lines.append(
                f"{idx}. {status_icon} {step.description}{duration_text}"
            )

            if step.status == PlanStepStatus.IN_PROGRESS or step.status == PlanStepStatus.COMPLETED:
                if step.started_at:
                    md_lines.append(f"   - Started: {step.started_at.isoformat()}")
                if step.completed_at:
                    md_lines.append(f"   - Completed: {step.completed_at.isoformat()}")
                if step.actual_duration_minutes:
                    md_lines.append(f"   - Duration: {step.actual_duration_minutes} minutes")

            if step.dependencies:
                md_lines.append(f"   - Dependencies: {', '.join(step.dependencies)}")

            md_lines.append("")

        # Add metadata footer
        md_lines.extend([
            "---",
            "",
            f"**Plan ID**: `{plan.id}`",
            f"**Last Modified**: {datetime.now().isoformat()}",
            "",
            "> Generated by AI Assistant Plan Generator",
        ])

        return "\n".join(md_lines)

    def _generate_default_steps(self, goal: str, description: str) -> List[str]:
        """
        Generate default steps based on the goal and description.

        Args:
            goal: The main goal
            description: Detailed description

        Returns:
            List of step descriptions
        """
        return [
            "Analyze requirements and constraints",
            "Research approaches and best practices",
            "Create detailed implementation plan",
            "Execute the plan with regular progress checks",
            "Review and validate outcomes",
            "Document results and lessons learned"
        ]

    def _estimate_duration(self, task_description: str) -> int:
        """
        Estimate duration for a task based on keywords.

        Args:
            task_description: Description of the task

        Returns:
            Estimated duration in minutes
        """
        desc_lower = task_description.lower()

        # Map keywords to durations
        if any(w in desc_lower for w in ['research', 'analysis', 'study', 'investigate']):
            return 120  # 2 hours
        elif any(w in desc_lower for w in ['create', 'develop', 'write', 'implement', 'build']):
            return 240  # 4 hours
        elif any(w in desc_lower for w in ['review', 'check', 'verify', 'validate', 'test']):
            return 60   # 1 hour
        elif any(w in desc_lower for w in ['meeting', 'discussion', 'sync', 'presentation']):
            return 60   # 1 hour
        elif any(w in desc_lower for w in ['documentation', 'document', 'comment']):
            return 90   # 1.5 hours

        return 45  # Default 45 minutes

    def _get_step_status_icon(self, status: PlanStepStatus) -> str:
        """
        Get an emoji icon for step status.

        Args:
            status: The PlanStepStatus

        Returns:
            Status icon string
        """
        status_icons = {
            PlanStepStatus.PENDING: "⬜",
            PlanStepStatus.IN_PROGRESS: "🟦",
            PlanStepStatus.COMPLETED: "✅",
            PlanStepStatus.FAILED: "❌",
            PlanStepStatus.SKIPPED: "⏭️",
        }
        return status_icons.get(status, "❓")

    def update_plan_status(self, plan_id: str, step_id: str, new_status: str) -> bool:
        """
        Update a step's status in a plan.

        Args:
            plan_id: The plan ID
            step_id: The step ID to update
            new_status: New status ('completed', 'failed', 'skipped')

        Returns:
            True if successful, False otherwise
        """
        plan = self.load_plan_from_vault(plan_id)
        if not plan:
            return False

        # Find and update the step
        for step in plan.steps:
            if step.id == step_id:
                if new_status == 'completed':
                    step.complete_step()
                elif new_status == 'failed':
                    step.fail_step()
                elif new_status == 'skipped':
                    step.skip_step()
                else:
                    return False

                plan._calculate_progress()

                # Save updated plan
                self.save_plan_to_vault(plan)
                return True

        return False

    def list_plans(self, status_filter: Optional[str] = None) -> List[Plan]:
        """
        List all plans in the vault, optionally filtered by status.

        Args:
            status_filter: Optional status to filter by (e.g., 'draft', 'in_progress')

        Returns:
            List of Plan objects
        """
        plans = []

        for json_file in self.plans_dir.glob("*.json"):
            plan = self.load_plan_from_vault(json_file.stem)
            if plan:
                if status_filter is None or plan.status.value == status_filter:
                    plans.append(plan)

        return sorted(plans, key=lambda p: p.created_at, reverse=True)

    def archive_plan(self, plan_id: str) -> bool:
        """
        Archive a plan by moving it to an Archive subdirectory.

        Args:
            plan_id: The plan ID to archive

        Returns:
            True if successful, False otherwise
        """
        archive_dir = self.plans_dir / "Archive"
        archive_dir.mkdir(exist_ok=True)

        md_file = self.plans_dir / f"{plan_id}.md"
        json_file = self.plans_dir / f"{plan_id}.json"

        success = True

        if md_file.exists():
            try:
                md_file.rename(archive_dir / md_file.name)
            except Exception as e:
                print(f"Error archiving markdown file: {e}")
                success = False

        if json_file.exists():
            try:
                json_file.rename(archive_dir / json_file.name)
            except Exception as e:
                print(f"Error archiving JSON file: {e}")
                success = False

        return success

    def restore_plan_from_archive(self, plan_id: str) -> bool:
        """
        Restore a plan from the Archive subdirectory.

        Args:
            plan_id: The plan ID to restore

        Returns:
            True if successful, False otherwise
        """
        archive_dir = self.plans_dir / "Archive"

        md_file = archive_dir / f"{plan_id}.md"
        json_file = archive_dir / f"{plan_id}.json"

        success = True

        if md_file.exists():
            try:
                md_file.rename(self.plans_dir / md_file.name)
            except Exception as e:
                print(f"Error restoring markdown file: {e}")
                success = False

        if json_file.exists():
            try:
                json_file.rename(self.plans_dir / json_file.name)
            except Exception as e:
                print(f"Error restoring JSON file: {e}")
                success = False

        return success

    def cleanup_old_plans(self, days_threshold: int = 30) -> int:
        """
        Archive completed plans older than the specified threshold.

        Args:
            days_threshold: Archive plans completed more than this many days ago

        Returns:
            Number of plans archived
        """
        from datetime import datetime, timedelta

        cutoff_date = datetime.now() - timedelta(days=days_threshold)
        archived_count = 0

        for plan in self.list_plans(status_filter='completed'):
            if plan.completed_at and plan.completed_at < cutoff_date:
                if self.archive_plan(plan.id):
                    archived_count += 1

        return archived_count

    def get_plan_statistics(self) -> Dict[str, int]:
        """
        Get statistics about all plans in the vault.

        Returns:
            Dictionary with plan statistics
        """
        plans = self.list_plans()

        stats = {
            'total': len(plans),
            'draft': 0,
            'approved': 0,
            'in_progress': 0,
            'completed': 0,
            'failed': 0,
            'cancelled': 0,
            'total_steps': 0,
            'completed_steps': 0,
            'total_estimated_minutes': 0,
        }

        for plan in plans:
            stats[plan.status.value] += 1
            stats['total_steps'] += len(plan.steps)
            stats['completed_steps'] += sum(
                1 for s in plan.steps if s.status.value == 'completed'
            )
            stats['total_estimated_minutes'] += sum(
                s.estimated_duration_minutes or 0 for s in plan.steps
            )

        return stats
