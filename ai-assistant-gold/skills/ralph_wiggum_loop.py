"""
Ralph Wiggum Loop — autonomous multi-step task completion skill.
Implements a Plan → Execute → Observe → Reflect → Repeat loop.
Named after Ralph Wiggum's "I'm helping!" spirit of autonomous action.

See Section 2D of the hackathon brief for the Ralph Wiggum loop concept.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from vault_manager import VaultManager  # type: ignore
except ImportError:
    VaultManager = object  # type: ignore


class LoopState:
    """Tracks the state of a single Ralph Wiggum loop execution."""

    def __init__(self, goal: str, max_iterations: int = 10):
        self.goal = goal
        self.max_iterations = max_iterations
        self.iteration = 0
        self.status = "running"  # running | completed | failed | awaiting_approval
        self.plan: List[str] = []
        self.completed_steps: List[str] = []
        self.observations: List[str] = []
        self.reflections: List[str] = []
        self.final_output: Optional[str] = None
        self.started_at = datetime.now().isoformat()
        self.ended_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal": self.goal,
            "max_iterations": self.max_iterations,
            "iteration": self.iteration,
            "status": self.status,
            "plan": self.plan,
            "completed_steps": self.completed_steps,
            "observations": self.observations,
            "reflections": self.reflections,
            "final_output": self.final_output,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
        }


class RalphWiggumLoop:
    """
    Autonomous multi-step task completion loop.

    The loop follows this cycle:
    1. PLAN   — Break the goal into concrete steps
    2. EXECUTE — Run the next step using registered skill handlers
    3. OBSERVE — Check the result of the step
    4. REFLECT — Decide whether to continue, stop, or request approval
    5. REPEAT  — Go back to EXECUTE with the next step

    Stops when:
    - All steps are completed (success)
    - Max iterations reached (graceful stop)
    - A step requires human approval (pauses, writes to vault/Approvals/)
    - An unrecoverable error occurs
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any] = None):
        self.vault_manager = vault_manager
        self.config = config or {}
        self.vault_path = Path(self.vault_manager.vault_path)

        # Registered skill handlers: name → callable
        self._skill_handlers: Dict[str, Callable] = {}

        # Loop execution log directory
        self.loop_log_dir = self.vault_path / "Plans" / "RalphLoops"
        self.loop_log_dir.mkdir(parents=True, exist_ok=True)

        # Register built-in skill handlers
        self._register_default_handlers()

    # ── Skill Registration ───────────────────────────────────────────────────

    def register_skill(self, name: str, handler: Callable):
        """
        Register a skill handler for the loop to call.

        Args:
            name: Skill identifier (used in plan steps)
            handler: Callable that takes (step: str, state: LoopState) and returns str result
        """
        self._skill_handlers[name] = handler

    def _register_default_handlers(self):
        """Register built-in skill handlers."""
        self._skill_handlers["post_social"] = self._handle_post_social
        self._skill_handlers["generate_plan"] = self._handle_generate_plan
        self._skill_handlers["run_audit"] = self._handle_run_audit
        self._skill_handlers["generate_briefing"] = self._handle_generate_briefing
        self._skill_handlers["request_approval"] = self._handle_request_approval
        self._skill_handlers["log_observation"] = self._handle_log_observation

    # ── Main Loop ────────────────────────────────────────────────────────────

    def run(self, goal: str, max_iterations: int = 10) -> LoopState:
        """
        Run the Ralph Wiggum loop for a given goal.

        Args:
            goal: High-level goal to achieve
            max_iterations: Safety cap on loop iterations

        Returns:
            Final LoopState with results
        """
        state = LoopState(goal, max_iterations)
        print(f"\n🤖 [RalphWiggumLoop] Starting: {goal}")
        print(f"   Max iterations: {max_iterations}")

        # Phase 1: PLAN
        state.plan = self._plan(goal)
        print(f"\n📋 Plan ({len(state.plan)} steps):")
        for i, step in enumerate(state.plan, 1):
            print(f"   {i}. {step}")

        # Phase 2-5: EXECUTE → OBSERVE → REFLECT → REPEAT
        for step in state.plan:
            if state.status != "running":
                break

            state.iteration += 1
            if state.iteration > max_iterations:
                state.status = "failed"
                state.reflections.append(f"Max iterations ({max_iterations}) reached. Stopping.")
                break

            print(f"\n▶️  [{state.iteration}/{max_iterations}] Executing: {step}")

            # EXECUTE
            result = self._execute_step(step, state)

            # OBSERVE
            observation = self._observe(step, result)
            state.observations.append(observation)
            print(f"   👁️  Observation: {observation}")

            # REFLECT
            reflection, should_continue = self._reflect(step, result, observation, state)
            state.reflections.append(reflection)
            print(f"   🧠 Reflection: {reflection}")

            if not should_continue:
                break

            state.completed_steps.append(step)

        # Finalize
        if state.status == "running":
            state.status = "completed"
            state.final_output = f"Goal achieved: {goal}"

        state.ended_at = datetime.now().isoformat()
        self._save_loop_log(state)

        print(f"\n{'✅' if state.status == 'completed' else '⚠️'} Loop finished: {state.status}")
        print(f"   Completed {len(state.completed_steps)}/{len(state.plan)} steps")

        return state

    # ── Loop Phases ──────────────────────────────────────────────────────────

    def _plan(self, goal: str) -> List[str]:
        """
        Break the goal into concrete, executable steps.
        Uses keyword matching to select appropriate steps.
        """
        goal_lower = goal.lower()

        # Pattern-based planning
        if "linkedin" in goal_lower or "post" in goal_lower:
            return [
                "generate_plan: Draft social media content for the goal",
                "request_approval: Review the drafted content before posting",
                "post_social: Post approved content to LinkedIn",
                "log_observation: Record post results and engagement",
            ]
        elif "audit" in goal_lower or "report" in goal_lower:
            return [
                "run_audit: Generate weekly business audit",
                "generate_briefing: Create CEO briefing from audit",
                "log_observation: Record audit completion",
            ]
        elif "invoice" in goal_lower or "accounting" in goal_lower:
            return [
                "generate_plan: Identify accounting tasks needed",
                "request_approval: Confirm accounting actions with human",
                "log_observation: Record accounting actions taken",
            ]
        else:
            # Generic goal decomposition
            return [
                f"generate_plan: Analyze and plan for: {goal}",
                "request_approval: Review plan before execution",
                f"log_observation: Record completion of: {goal}",
            ]

    def _execute_step(self, step: str, state: LoopState) -> str:
        """Execute a single step using the appropriate skill handler."""
        # Parse skill name from step (format: "skill_name: description")
        if ":" in step:
            skill_name, description = step.split(":", 1)
            skill_name = skill_name.strip()
            description = description.strip()
        else:
            skill_name = "log_observation"
            description = step

        handler = self._skill_handlers.get(skill_name)
        if handler:
            try:
                return handler(description, state)
            except Exception as e:
                return f"ERROR: {str(e)}"
        else:
            return f"No handler for skill '{skill_name}' — step logged only"

    def _observe(self, step: str, result: str) -> str:
        """Observe the result of a step and summarize it."""
        if result.startswith("ERROR"):
            return f"Step failed: {result}"
        elif "approval" in step.lower():
            return "Approval requested — awaiting human review"
        elif result:
            return f"Step completed successfully: {result[:100]}"
        else:
            return "Step completed with no output"

    def _reflect(self, step: str, result: str, observation: str, state: LoopState):
        """
        Reflect on the observation and decide whether to continue.

        Returns:
            (reflection_text, should_continue)
        """
        if result.startswith("ERROR"):
            state.status = "failed"
            return f"Unrecoverable error in step '{step}'. Stopping loop.", False

        if "awaiting_approval" in state.status:
            return "Paused for human approval. Loop will resume when approval is granted.", False

        if "approval" in observation.lower():
            state.status = "awaiting_approval"
            return "Human approval required. Writing to vault/Approvals/ and pausing.", False

        remaining = len(state.plan) - len(state.completed_steps) - 1
        if remaining <= 0:
            return "All steps completed. Goal achieved.", True

        return f"Step successful. {remaining} step(s) remaining.", True

    # ── Built-in Skill Handlers ──────────────────────────────────────────────

    def _handle_post_social(self, description: str, state: LoopState) -> str:
        """Post content to social media."""
        try:
            from skills.social_media_skill import SocialMediaSkill  # type: ignore
            skill = SocialMediaSkill(self.vault_manager, self.config)
            results = skill.post_to_all_platforms(f"[AI-Generated] {description}")
            successes = [p for p, r in results.items() if r.get("success")]
            return f"Posted to: {', '.join(successes)}"
        except Exception as e:
            return f"ERROR: {e}"

    def _handle_generate_plan(self, description: str, state: LoopState) -> str:
        """Generate a plan file in the vault."""
        try:
            from skills.plan_generator import PlanGeneratorSkill  # type: ignore
            skill = PlanGeneratorSkill(self.vault_manager)
            plan = skill.generate_plan(
                goal=description,
                description=f"Auto-generated plan for Ralph Wiggum loop: {state.goal}",
                tags=["ralph_wiggum", "auto_generated"],
            )
            filename = skill.save_plan_to_vault(plan)
            return f"Plan saved: {filename}"
        except Exception as e:
            return f"ERROR: {e}"

    def _handle_run_audit(self, description: str, state: LoopState) -> str:
        """Run the weekly audit skill."""
        try:
            from skills.weekly_audit_skill import WeeklyAuditSkill  # type: ignore
            skill = WeeklyAuditSkill(self.vault_manager, self.config)
            filepath = skill.generate_weekly_audit()
            return f"Audit saved: {filepath}"
        except Exception as e:
            return f"ERROR: {e}"

    def _handle_generate_briefing(self, description: str, state: LoopState) -> str:
        """Generate a CEO briefing."""
        try:
            from skills.ceo_briefing_skill import CEOBriefingSkill  # type: ignore
            skill = CEOBriefingSkill(self.vault_manager, self.config)
            filepath = skill.generate_briefing()
            return f"Briefing saved: {filepath}"
        except Exception as e:
            return f"ERROR: {e}"

    def _handle_request_approval(self, description: str, state: LoopState) -> str:
        """Write an approval request to vault/Approvals/."""
        approvals_dir = self.vault_path / "Approvals"
        approvals_dir.mkdir(exist_ok=True)

        filename = f"ralph_loop_{datetime.now().strftime('%Y%m%d_%H%M%S')}.approval_request"
        filepath = approvals_dir / filename
        content = (
            f"# Approval Request\n\n"
            f"**Goal**: {state.goal}\n"
            f"**Step**: {description}\n"
            f"**Iteration**: {state.iteration}\n"
            f"**Requested**: {datetime.now().isoformat()}\n\n"
            f"## To Approve\n\n"
            f"Create a file named `{filename.replace('.approval_request', '.approval')}` "
            f"in this folder with the content `APPROVED: <reason>`\n\n"
            f"## Completed Steps So Far\n\n"
            + "\n".join(f"- {s}" for s in state.completed_steps)
        )
        filepath.write_text(content, encoding="utf-8")
        state.status = "awaiting_approval"
        return f"Approval request written: {filename}"

    def _handle_log_observation(self, description: str, state: LoopState) -> str:
        """Log an observation to the loop state."""
        return f"Logged: {description}"

    # ── Persistence ──────────────────────────────────────────────────────────

    def _save_loop_log(self, state: LoopState):
        """Save the loop execution log to vault/Plans/RalphLoops/."""
        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ralph_loop_{now}.json"
        filepath = self.loop_log_dir / filename
        filepath.write_text(json.dumps(state.to_dict(), indent=2), encoding="utf-8")

        # Also save a human-readable markdown version
        md_filename = f"ralph_loop_{now}.md"
        md_path = self.loop_log_dir / md_filename
        md_content = self._loop_state_to_markdown(state)
        md_path.write_text(md_content, encoding="utf-8")

        print(f"   💾 Loop log saved: {md_filename}")

    def _loop_state_to_markdown(self, state: LoopState) -> str:
        """Convert loop state to a readable markdown document."""
        status_icon = "✅" if state.status == "completed" else "⚠️"
        lines = [
            f"# Ralph Wiggum Loop — {state.started_at[:10]}",
            "",
            f"**Goal**: {state.goal}",
            f"**Status**: {status_icon} {state.status.upper()}",
            f"**Iterations**: {state.iteration}/{state.max_iterations}",
            f"**Started**: {state.started_at}",
            f"**Ended**: {state.ended_at or 'N/A'}",
            "",
            "## Plan",
            "",
        ]
        for i, step in enumerate(state.plan, 1):
            done = step in state.completed_steps
            lines.append(f"{'- [x]' if done else '- [ ]'} {step}")

        lines += ["", "## Execution Log", ""]
        for i, (obs, ref) in enumerate(zip(state.observations, state.reflections), 1):
            lines.append(f"### Iteration {i}")
            lines.append(f"- **Observation**: {obs}")
            lines.append(f"- **Reflection**: {ref}")
            lines.append("")

        if state.final_output:
            lines += ["## Final Output", "", state.final_output, ""]

        lines += ["---", f"*Generated by RalphWiggumLoop — {datetime.now().isoformat()}*"]
        return "\n".join(lines)
