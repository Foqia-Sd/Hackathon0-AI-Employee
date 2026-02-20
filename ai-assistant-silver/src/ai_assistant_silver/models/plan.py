"""
Plan data model with state transition logic for the Silver-tier Functional AI Assistant
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
import uuid


class PlanStatus(str, Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PlanStepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PlanStep(BaseModel):
    """Represents a single step in a plan."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    description: str = Field(..., min_length=1, max_length=1000)
    status: PlanStepStatus = Field(default=PlanStepStatus.PENDING)
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_duration_minutes: Optional[int] = Field(None, ge=1)
    actual_duration_minutes: Optional[int] = None
    dependencies: List[str] = Field(default=[])
    metadata: Dict[str, str] = Field(default={})

    def start_step(self):
        """Mark the step as started."""
        self.status = PlanStepStatus.IN_PROGRESS
        self.started_at = datetime.now()

    def complete_step(self):
        """Mark the step as completed."""
        self.status = PlanStepStatus.COMPLETED
        self.completed_at = datetime.now()
        if self.started_at:
            self.actual_duration_minutes = int((self.completed_at - self.started_at).total_seconds() / 60)

    def fail_step(self):
        """Mark the step as failed."""
        self.status = PlanStepStatus.FAILED
        self.completed_at = datetime.now()

    def skip_step(self):
        """Mark the step as skipped."""
        self.status = PlanStepStatus.SKIPPED
        self.completed_at = datetime.now()


class Plan(BaseModel):
    """
    Represents a plan with steps and state transition logic.

    Plans define goals, steps to achieve them, and track progress through
    different states in the AI assistant system.
    """
    # Unique identifier
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier for the plan")

    # Plan metadata
    title: str = Field(..., min_length=1, max_length=200, description="Title of the plan")
    description: str = Field(..., min_length=1, max_length=5000, description="Detailed description of the plan")
    goal: str = Field(..., min_length=1, max_length=1000, description="Specific goal of the plan")

    # Status and timestamps
    status: PlanStatus = Field(default=PlanStatus.DRAFT, description="Current status of the plan")
    created_at: datetime = Field(default_factory=datetime.now, description="When the plan was created")
    updated_at: datetime = Field(default_factory=datetime.now, description="When the plan was last updated")
    started_at: Optional[datetime] = Field(None, description="When the plan execution started")
    completed_at: Optional[datetime] = Field(None, description="When the plan was completed")

    # Plan details
    steps: List[PlanStep] = Field(default=[], description="Steps required to complete the plan")
    priority: int = Field(default=1, ge=1, le=5, description="Priority level (1-5, higher is more urgent)")
    estimated_completion_days: Optional[int] = Field(None, ge=1, description="Estimated days to complete")

    # Metadata and tracking
    tags: List[str] = Field(default=[], description="Tags for categorization and search")
    metadata: Dict[str, str] = Field(default={}, description="Additional metadata")
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0, description="Progress percentage")

    def start_plan(self):
        """Start the plan execution."""
        if self.status != PlanStatus.APPROVED:
            raise ValueError("Plan must be approved before starting")

        self.status = PlanStatus.IN_PROGRESS
        self.started_at = datetime.now()
        self.updated_at = datetime.now()

        # Start the first step if available
        if self.steps:
            first_step = self.steps[0]
            if first_step.status == PlanStepStatus.PENDING:
                first_step.start_step()

        self._calculate_progress()

    def advance_to_next_step(self):
        """Advance to the next step in the plan."""
        if self.status != PlanStatus.IN_PROGRESS:
            raise ValueError("Plan must be in progress to advance steps")

        current_index = -1
        for i, step in enumerate(self.steps):
            if step.status in [PlanStepStatus.IN_PROGRESS, PlanStepStatus.PENDING]:
                current_index = i
                break

        # Find next pending step that doesn't have unmet dependencies
        for i in range(current_index + 1, len(self.steps)):
            step = self.steps[i]

            # Check if all dependencies are completed
            all_deps_met = True
            for dep_id in step.dependencies:
                dep_step = next((s for s in self.steps if s.id == dep_id), None)
                if dep_step and dep_step.status != PlanStepStatus.COMPLETED:
                    all_deps_met = False
                    break

            if all_deps_met and step.status == PlanStepStatus.PENDING:
                step.start_step()
                break

        self._calculate_progress()

    def complete_step_by_id(self, step_id: str):
        """Complete a specific step by ID."""
        step = next((s for s in self.steps if s.id == step_id), None)
        if not step:
            raise ValueError(f"Step with ID {step_id} not found")

        step.complete_step()

        # Check if all steps are completed
        all_completed = all(s.status in [PlanStepStatus.COMPLETED, PlanStepStatus.SKIPPED] for s in self.steps)
        if all_completed and self.status == PlanStatus.IN_PROGRESS:
            self.complete_plan()

        self._calculate_progress()

    def complete_plan(self):
        """Mark the plan as completed."""
        if not all(s.status in [PlanStepStatus.COMPLETED, PlanStepStatus.SKIPPED] for s in self.steps if s.status != PlanStepStatus.PENDING):
            raise ValueError("Cannot complete plan with uncompleted steps")

        self.status = PlanStatus.COMPLETED
        self.completed_at = datetime.now()
        self.updated_at = datetime.now()

    def cancel_plan(self):
        """Cancel the plan."""
        if self.status in [PlanStatus.COMPLETED, PlanStatus.FAILED]:
            raise ValueError("Cannot cancel a completed or failed plan")

        self.status = PlanStatus.CANCELLED
        self.updated_at = datetime.now()

    def fail_plan(self):
        """Mark the plan as failed."""
        self.status = PlanStatus.FAILED
        self.updated_at = datetime.now()

    def approve_plan(self):
        """Approve the plan for execution."""
        if self.status != PlanStatus.DRAFT:
            raise ValueError("Plan must be in draft status to approve")

        if not self.steps:
            raise ValueError("Plan must have at least one step to approve")

        self.status = PlanStatus.APPROVED
        self.updated_at = datetime.now()

    def add_step(self, step: PlanStep):
        """Add a step to the plan."""
        self.steps.append(step)
        self._calculate_progress()

    def _calculate_progress(self):
        """Calculate the progress percentage based on completed steps."""
        if not self.steps:
            self.progress_percentage = 0.0
            return

        completed_steps = sum(1 for step in self.steps if step.status in [PlanStepStatus.COMPLETED, PlanStepStatus.SKIPPED])
        self.progress_percentage = (completed_steps / len(self.steps)) * 100.0
        self.updated_at = datetime.now()


# Example usage:
if __name__ == "__main__":
    # Create a sample plan
    sample_plan = Plan(
        title="LinkedIn Content Strategy",
        description="Create and schedule LinkedIn business posts for Q1",
        goal="Increase business engagement on LinkedIn by 25%",
        priority=3
    )

    # Add steps to the plan
    step1 = PlanStep(
        description="Research trending topics in the industry",
        estimated_duration_minutes=120
    )
    step2 = PlanStep(
        description="Draft 10 LinkedIn posts",
        estimated_duration_minutes=240,
        dependencies=[step1.id]  # Step 2 depends on Step 1
    )
    step3 = PlanStep(
        description="Schedule posts for next month",
        estimated_duration_minutes=60,
        dependencies=[step2.id]  # Step 3 depends on Step 2
    )

    sample_plan.add_step(step1)
    sample_plan.add_step(step2)
    sample_plan.add_step(step3)

    print(f"Created plan: {sample_plan.title}")
    print(f"Status: {sample_plan.status}")
    print(f"Steps: {len(sample_plan.steps)}")
    print(f"Progress: {sample_plan.progress_percentage}%")

    # Approve and start the plan
    sample_plan.approve_plan()
    sample_plan.start_plan()
    print(f"After approval: {sample_plan.status}")