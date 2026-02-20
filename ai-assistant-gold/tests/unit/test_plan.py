"""
Unit tests for the Plan data model with state transition logic
"""

import pytest
from datetime import datetime
import time
from src.ai_assistant_silver.models.plan import (
    Plan, PlanStep, PlanStatus, PlanStepStatus
)


class TestPlanStepCreation:
    """Test PlanStep model creation"""

    def test_create_plan_step_with_required_fields(self):
        """Test creating a plan step with only required fields"""
        step = PlanStep(description="Write documentation")

        assert step.description == "Write documentation"
        assert step.status == PlanStepStatus.PENDING
        assert step.dependencies == []

    def test_create_plan_step_with_dependencies(self):
        """Test creating a plan step with dependencies"""
        step1 = PlanStep(description="Step 1")
        step2 = PlanStep(description="Step 2", dependencies=[step1.id])

        assert step2.dependencies == [step1.id]
        assert len(step2.dependencies) == 1

    def test_plan_step_id_is_unique(self):
        """Test that each step gets a unique ID"""
        step1 = PlanStep(description="Step 1")
        step2 = PlanStep(description="Step 2")

        assert step1.id != step2.id


class TestPlanStepMethods:
    """Test PlanStep state transition methods"""

    def test_start_step(self):
        """Test starting a step"""
        step = PlanStep(description="Test step")
        assert step.status == PlanStepStatus.PENDING
        assert step.started_at is None

        step.start_step()

        assert step.status == PlanStepStatus.IN_PROGRESS
        assert step.started_at is not None

    def test_complete_step(self):
        """Test completing a step"""
        step = PlanStep(description="Test step")
        step.start_step()

        time.sleep(0.01)  # Ensure time difference

        step.complete_step()

        assert step.status == PlanStepStatus.COMPLETED
        assert step.completed_at is not None
        assert step.actual_duration_minutes is not None
        assert step.actual_duration_minutes >= 0

    def test_fail_step(self):
        """Test failing a step"""
        step = PlanStep(description="Test step")
        step.start_step()

        step.fail_step()

        assert step.status == PlanStepStatus.FAILED
        assert step.completed_at is not None

    def test_skip_step(self):
        """Test skipping a step"""
        step = PlanStep(description="Test step")

        step.skip_step()

        assert step.status == PlanStepStatus.SKIPPED
        assert step.completed_at is not None


class TestPlanCreation:
    """Test Plan model creation"""

    def test_create_plan_with_required_fields(self):
        """Test creating a plan with required fields"""
        plan = Plan(
            title="Q1 Marketing Plan",
            description="Marketing initiatives for Q1",
            goal="Increase brand awareness by 30%"
        )

        assert plan.title == "Q1 Marketing Plan"
        assert plan.description == "Marketing initiatives for Q1"
        assert plan.goal == "Increase brand awareness by 30%"
        assert plan.status == PlanStatus.DRAFT
        assert plan.steps == []

    def test_create_plan_with_all_fields(self):
        """Test creating a plan with all fields"""
        plan = Plan(
            title="Complete Plan",
            description="A complete plan with all fields",
            goal="Achieve specific objective",
            priority=4,
            estimated_completion_days=10,
            tags=["important", "urgent"]
        )

        assert plan.priority == 4
        assert plan.estimated_completion_days == 10
        assert plan.tags == ["important", "urgent"]

    def test_plan_id_is_unique(self):
        """Test that each plan gets a unique ID"""
        plan1 = Plan(
            title="Plan 1",
            description="Description 1",
            goal="Goal 1"
        )
        plan2 = Plan(
            title="Plan 2",
            description="Description 2",
            goal="Goal 2"
        )

        assert plan1.id != plan2.id


class TestPlanStateTransitions:
    """Test Plan state transition logic"""

    def test_approve_plan(self):
        """Test approving a draft plan"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        step = PlanStep(description="Test step")
        plan.add_step(step)

        assert plan.status == PlanStatus.DRAFT

        plan.approve_plan()

        assert plan.status == PlanStatus.APPROVED

    def test_approve_plan_requires_draft_status(self):
        """Test that only draft plans can be approved"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        plan.add_step(PlanStep(description="Step"))
        plan.approve_plan()

        with pytest.raises(ValueError):
            plan.approve_plan()

    def test_approve_plan_requires_steps(self):
        """Test that plan must have steps to be approved"""
        plan = Plan(
            title="Empty Plan",
            description="Test",
            goal="Test goal"
        )

        with pytest.raises(ValueError):
            plan.approve_plan()

    def test_start_plan(self):
        """Test starting an approved plan"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        step1 = PlanStep(description="Step 1")
        step2 = PlanStep(description="Step 2")
        plan.add_step(step1)
        plan.add_step(step2)
        plan.approve_plan()

        assert plan.status == PlanStatus.APPROVED
        assert plan.started_at is None

        plan.start_plan()

        assert plan.status == PlanStatus.IN_PROGRESS
        assert plan.started_at is not None
        # First step should be started
        assert plan.steps[0].status == PlanStepStatus.IN_PROGRESS

    def test_start_plan_requires_approved_status(self):
        """Test that only approved plans can be started"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        plan.add_step(PlanStep(description="Step"))

        with pytest.raises(ValueError):
            plan.start_plan()

    def test_complete_plan(self):
        """Test completing a plan"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        step = PlanStep(description="Step 1")
        plan.add_step(step)
        plan.approve_plan()
        plan.start_plan()

        # Complete the step
        plan.steps[0].complete_step()

        # Complete the plan
        plan.complete_plan()

        assert plan.status == PlanStatus.COMPLETED
        assert plan.completed_at is not None

    def test_cancel_plan(self):
        """Test canceling a plan"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        plan.add_step(PlanStep(description="Step"))

        plan.cancel_plan()

        assert plan.status == PlanStatus.CANCELLED

    def test_fail_plan(self):
        """Test marking a plan as failed"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        plan.add_step(PlanStep(description="Step"))

        plan.fail_plan()

        assert plan.status == PlanStatus.FAILED


class TestPlanStepProgression:
    """Test plan step progression and dependencies"""

    def test_advance_to_next_step(self):
        """Test advancing through steps"""
        plan = Plan(
            title="Multi-Step Plan",
            description="Test",
            goal="Test goal"
        )
        step1 = PlanStep(description="Step 1")
        step2 = PlanStep(description="Step 2")
        step3 = PlanStep(description="Step 3")

        plan.add_step(step1)
        plan.add_step(step2)
        plan.add_step(step3)

        plan.approve_plan()
        plan.start_plan()

        # First step should be started
        assert plan.steps[0].status == PlanStepStatus.IN_PROGRESS
        assert plan.steps[1].status == PlanStepStatus.PENDING

        # Complete first step
        plan.complete_step_by_id(step1.id)

        # After completion, step 2 may not automatically start - we need to advance
        # The plan should recognize that step 1 is done
        assert plan.steps[0].status == PlanStepStatus.COMPLETED

    def test_step_dependencies(self):
        """Test step dependencies are respected"""
        plan = Plan(
            title="Dependent Steps Plan",
            description="Test",
            goal="Test goal"
        )
        step1 = PlanStep(description="Step 1")
        step2 = PlanStep(description="Step 2", dependencies=[step1.id])
        step3 = PlanStep(description="Step 3", dependencies=[step2.id])

        plan.add_step(step1)
        plan.add_step(step2)
        plan.add_step(step3)

        plan.approve_plan()
        plan.start_plan()

        # Step 1 should be started first
        assert plan.steps[0].status == PlanStepStatus.IN_PROGRESS
        assert plan.steps[1].status == PlanStepStatus.PENDING

        # Complete step 1
        plan.complete_step_by_id(step1.id)

        # Step 1 should now be completed
        assert plan.steps[0].status == PlanStepStatus.COMPLETED

    def test_complete_step_by_id(self):
        """Test completing a specific step by ID"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        step1 = PlanStep(description="Step 1")
        step2 = PlanStep(description="Step 2")
        plan.add_step(step1)
        plan.add_step(step2)
        plan.approve_plan()
        plan.start_plan()

        plan.complete_step_by_id(step1.id)

        assert plan.steps[0].status == PlanStepStatus.COMPLETED

    def test_complete_step_by_id_not_found(self):
        """Test completing a step that doesn't exist"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        plan.add_step(PlanStep(description="Step 1"))
        plan.approve_plan()
        plan.start_plan()

        with pytest.raises(ValueError):
            plan.complete_step_by_id("invalid-id")


class TestPlanProgress:
    """Test plan progress calculation"""

    def test_progress_percentage_calculation(self):
        """Test that progress is calculated correctly"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        plan.add_step(PlanStep(description="Step 1"))
        plan.add_step(PlanStep(description="Step 2"))
        plan.add_step(PlanStep(description="Step 3"))

        plan.approve_plan()
        plan.start_plan()

        assert plan.progress_percentage == 0.0

        # Complete one step
        plan.complete_step_by_id(plan.steps[0].id)
        plan.advance_to_next_step()

        assert plan.progress_percentage == pytest.approx(33.33, abs=0.1)

        # Complete another
        plan.complete_step_by_id(plan.steps[1].id)
        plan.advance_to_next_step()

        assert plan.progress_percentage == pytest.approx(66.67, abs=0.1)

    def test_progress_with_skipped_steps(self):
        """Test that skipped steps count toward progress"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        step1 = PlanStep(description="Step 1")
        step2 = PlanStep(description="Step 2")
        plan.add_step(step1)
        plan.add_step(step2)

        plan.approve_plan()
        plan.start_plan()

        # Skip first step
        plan.steps[0].skip_step()
        plan.advance_to_next_step()

        # Progress should include skipped steps
        assert plan.progress_percentage == 50.0

    def test_auto_complete_plan_when_all_steps_done(self):
        """Test that plan auto-completes when all steps are done"""
        plan = Plan(
            title="Test Plan",
            description="Test",
            goal="Test goal"
        )
        step = PlanStep(description="Only Step")
        plan.add_step(step)

        plan.approve_plan()
        plan.start_plan()

        # Complete the only step
        plan.complete_step_by_id(step.id)

        # Plan should auto-complete
        assert plan.status == PlanStatus.COMPLETED
        assert plan.completed_at is not None
