"""
Error Recovery Skill — wraps skill execution with retry logic,
fallback strategies, and graceful degradation.
Logs all errors to the audit log and vault/Needs_Action/.
"""

import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from vault_manager import VaultManager  # type: ignore
except ImportError:
    VaultManager = object  # type: ignore


class RecoveryStrategy:
    """Defines how to recover from a specific error type."""
    RETRY = "retry"
    FALLBACK = "fallback"
    SKIP = "skip"
    ESCALATE = "escalate"


class ErrorRecoverySkill:
    """
    Agent Skill for error recovery and graceful degradation.

    Wraps any skill or function call with:
    - Configurable retry logic with exponential backoff
    - Fallback function support
    - Graceful degradation (continue with reduced functionality)
    - Error logging to audit log and vault/Needs_Action/
    - Error summary reporting
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any] = None):
        self.vault_manager = vault_manager
        self.config = config or {}
        self.vault_path = Path(self.vault_manager.vault_path)

        # Error history for this session
        self._error_history: List[Dict[str, Any]] = []

        # Default retry config
        self.default_max_retries = config.get("max_retries", 3)
        self.default_retry_delay = config.get("retry_delay_seconds", 2)
        self.default_backoff_factor = config.get("backoff_factor", 2.0)

    # ── Main Interface ───────────────────────────────────────────────────────

    def execute_with_recovery(
        self,
        func: Callable,
        args: tuple = (),
        kwargs: Dict = None,
        skill_name: str = "unknown",
        max_retries: Optional[int] = None,
        fallback: Optional[Callable] = None,
        strategy: str = RecoveryStrategy.RETRY,
    ) -> Tuple[bool, Any]:
        """
        Execute a function with error recovery.

        Args:
            func: The function to execute
            args: Positional arguments for the function
            kwargs: Keyword arguments for the function
            skill_name: Name of the skill (for logging)
            max_retries: Override default max retries
            fallback: Optional fallback function if all retries fail
            strategy: Recovery strategy to use

        Returns:
            (success: bool, result: Any)
        """
        kwargs = kwargs or {}
        max_retries = max_retries if max_retries is not None else self.default_max_retries
        retry_delay = self.default_retry_delay

        last_error = None

        for attempt in range(max_retries + 1):
            try:
                result = func(*args, **kwargs)
                if attempt > 0:
                    print(f"[ErrorRecovery] ✅ {skill_name} succeeded on attempt {attempt + 1}")
                return True, result

            except Exception as e:
                last_error = e
                error_info = {
                    "skill": skill_name,
                    "attempt": attempt + 1,
                    "max_retries": max_retries,
                    "error": str(e),
                    "traceback": traceback.format_exc(),
                    "timestamp": datetime.now().isoformat(),
                }
                self._error_history.append(error_info)

                print(f"[ErrorRecovery] ❌ {skill_name} failed (attempt {attempt + 1}/{max_retries + 1}): {e}")

                if attempt < max_retries:
                    print(f"[ErrorRecovery] ⏳ Retrying in {retry_delay:.1f}s...")
                    time.sleep(retry_delay)
                    retry_delay *= self.default_backoff_factor  # Exponential backoff

        # All retries exhausted
        self._handle_final_failure(skill_name, last_error, strategy)

        # Try fallback if provided
        if fallback:
            try:
                print(f"[ErrorRecovery] 🔄 Trying fallback for {skill_name}...")
                result = fallback(*args, **kwargs)
                print(f"[ErrorRecovery] ✅ Fallback succeeded for {skill_name}")
                return True, result
            except Exception as fallback_error:
                print(f"[ErrorRecovery] ❌ Fallback also failed: {fallback_error}")
                self._log_to_needs_action(skill_name, last_error)
                return False, None

        self._log_to_needs_action(skill_name, last_error)
        return False, None

    def execute_gracefully(
        self,
        func: Callable,
        args: tuple = (),
        kwargs: Dict = None,
        skill_name: str = "unknown",
        default_value: Any = None,
    ) -> Any:
        """
        Execute a function and return a default value on failure (graceful degradation).

        Args:
            func: The function to execute
            args: Positional arguments
            kwargs: Keyword arguments
            skill_name: Name for logging
            default_value: Value to return if execution fails

        Returns:
            Function result or default_value on failure
        """
        success, result = self.execute_with_recovery(
            func, args, kwargs or {}, skill_name, max_retries=1
        )
        if success:
            return result
        print(f"[ErrorRecovery] ⚠️ Graceful degradation: returning default for {skill_name}")
        return default_value

    # ── Error Handling ───────────────────────────────────────────────────────

    def _handle_final_failure(self, skill_name: str, error: Exception, strategy: str):
        """Handle a skill that has exhausted all retries."""
        print(f"[ErrorRecovery] 🚨 {skill_name} failed after all retries. Strategy: {strategy}")

        # Log to audit log
        try:
            from audit_logger import AuditLogger, ActionType, ActionStatus  # type: ignore
            logger = AuditLogger(self.vault_path / "Audit_Logs")
            logger.log_error(
                error_message=str(error),
                component=skill_name,
                details={"strategy": strategy, "retries_exhausted": True},
            )
        except Exception:
            pass  # Don't let audit logging failure cascade

    def _log_to_needs_action(self, skill_name: str, error: Exception):
        """Write a failure notice to vault/Needs_Action/ for human review."""
        needs_action_dir = self.vault_path / "Needs_Action"
        needs_action_dir.mkdir(exist_ok=True)

        now = datetime.now()
        filename = f"error_{skill_name}_{now.strftime('%Y%m%d_%H%M%S')}.md"
        filepath = needs_action_dir / filename

        content = (
            f"# ❌ Skill Failure: {skill_name}\n\n"
            f"**Time**: {now.isoformat()}\n"
            f"**Skill**: {skill_name}\n"
            f"**Error**: {str(error)}\n\n"
            f"## Action Required\n\n"
            f"The `{skill_name}` skill failed after all retry attempts.\n"
            f"Please investigate and resolve the issue.\n\n"
            f"## Error History (this session)\n\n"
        )

        session_errors = [e for e in self._error_history if e["skill"] == skill_name]
        for err in session_errors[-5:]:
            content += f"- **Attempt {err['attempt']}** ({err['timestamp']}): {err['error']}\n"

        content += f"\n---\n*Logged by ErrorRecoverySkill — {now.isoformat()}*"
        filepath.write_text(content, encoding="utf-8")
        print(f"[ErrorRecovery] 📝 Failure logged to: {filename}")

    # ── Reporting ────────────────────────────────────────────────────────────

    def get_error_summary(self) -> Dict[str, Any]:
        """Get a summary of all errors in this session."""
        by_skill: Dict[str, int] = {}
        for err in self._error_history:
            skill = err["skill"]
            by_skill[skill] = by_skill.get(skill, 0) + 1

        return {
            "total_errors": len(self._error_history),
            "errors_by_skill": by_skill,
            "recent_errors": self._error_history[-5:],
        }

    def generate_error_report(self) -> str:
        """Generate a markdown error report for the current session."""
        summary = self.get_error_summary()
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        lines = [
            f"# Error Recovery Report — {now}",
            "",
            f"- **Total Errors**: {summary['total_errors']}",
            "",
            "## Errors by Skill",
            "",
        ]

        for skill, count in summary["errors_by_skill"].items():
            lines.append(f"- **{skill}**: {count} error(s)")

        lines += ["", "## Recent Errors", ""]
        for err in summary["recent_errors"]:
            lines.append(
                f"- **{err['timestamp']}** | {err['skill']} (attempt {err['attempt']}): {err['error']}"
            )

        return "\n".join(lines)
