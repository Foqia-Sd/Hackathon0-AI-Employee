"""
Audit Logger for tracking all AI actions and decisions
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from enum import Enum


class ActionType(str, Enum):
    """Types of actions that are audited."""
    ITEM_CREATED = "item_created"
    ITEM_MOVED = "item_moved"
    ITEM_CLASSIFIED = "item_classified"
    PLAN_CREATED = "plan_created"
    PLAN_UPDATED = "plan_updated"
    PLAN_STEP_COMPLETED = "plan_step_completed"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"
    SKILL_EXECUTED = "skill_executed"
    WATCHER_RUN = "watcher_run"
    EXTERNAL_ACTION = "external_action"
    SYSTEM_EVENT = "system_event"
    ERROR_OCCURRED = "error_occurred"


class ActionStatus(str, Enum):
    """Status of an action."""
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"
    CANCELLED = "cancelled"


class AuditEntry:
    """A single audit log entry."""

    def __init__(
        self,
        action_type: ActionType,
        actor: str,
        target_id: Optional[str] = None,
        target_type: Optional[str] = None,
        status: ActionStatus = ActionStatus.SUCCESS,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.timestamp = datetime.now()
        self.action_type = action_type
        self.actor = actor  # Who/what performed the action (e.g., "user", "classifier_skill", "system")
        self.target_id = target_id  # ID of the object being acted upon
        self.target_type = target_type  # Type of the target (e.g., "item", "plan", "approval")
        self.status = status
        self.details = details or {}
        self.metadata: Dict[str, Any] = {}

    def add_metadata(self, key: str, value: Any):
        """Add metadata to the entry."""
        self.metadata[key] = value

    def to_dict(self) -> Dict[str, Any]:
        """Convert entry to dictionary for JSON serialization."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "action_type": self.action_type.value,
            "actor": self.actor,
            "target_id": self.target_id,
            "target_type": self.target_type,
            "status": self.status.value,
            "details": self.details,
            "metadata": self.metadata,
        }

    def to_markdown_line(self) -> str:
        """Convert entry to a single-line markdown format for logs."""
        time_str = self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        action_str = self.action_type.value.replace("_", " ").title()
        status_icon = "✅" if self.status == ActionStatus.SUCCESS else "❌"

        detail_str = ", ".join(
            f"{k}={v}" for k, v in self.details.items()
        ) if self.details else ""

        if detail_str:
            return f"{status_icon} [{time_str}] {action_str} by {self.actor} on {self.target_type}:{self.target_id} ({detail_str})"
        else:
            return f"{status_icon} [{time_str}] {action_str} by {self.actor} on {self.target_type}:{self.target_id}"


class AuditLogger:
    """
    Centralized audit logging for all AI assistant actions.
    Logs are stored as both JSON (for programmatic access) and Markdown (for human reading).
    """

    def __init__(self, logs_dir: Optional[Path] = None):
        self.logs_dir = logs_dir or Path("vault/Audit_Logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.entries: List[AuditEntry] = []
        self._load_existing_logs()

    def log_action(
        self,
        action_type: ActionType,
        actor: str,
        target_id: Optional[str] = None,
        target_type: Optional[str] = None,
        status: ActionStatus = ActionStatus.SUCCESS,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """
        Log an action.

        Args:
            action_type: Type of action
            actor: Who/what performed the action
            target_id: ID of the target object
            target_type: Type of the target object
            status: Status of the action
            details: Additional details about the action

        Returns:
            The created AuditEntry
        """
        entry = AuditEntry(
            action_type=action_type,
            actor=actor,
            target_id=target_id,
            target_type=target_type,
            status=status,
            details=details or {},
        )

        self.entries.append(entry)
        self._persist_entry(entry)

        return entry

    def log_item_action(
        self,
        action_type: ActionType,
        item_id: str,
        actor: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an action on an item."""
        return self.log_action(
            action_type=action_type,
            actor=actor,
            target_id=item_id,
            target_type="item",
            details=details,
        )

    def log_plan_action(
        self,
        action_type: ActionType,
        plan_id: str,
        actor: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an action on a plan."""
        return self.log_action(
            action_type=action_type,
            actor=actor,
            target_id=plan_id,
            target_type="plan",
            details=details,
        )

    def log_skill_execution(
        self,
        skill_name: str,
        operation: str,
        status: ActionStatus,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log a skill execution."""
        full_details = details or {}
        full_details["operation"] = operation

        return self.log_action(
            action_type=ActionType.SKILL_EXECUTED,
            actor=f"skill:{skill_name}",
            target_type="skill",
            target_id=skill_name,
            status=status,
            details=full_details,
        )

    def log_error(
        self,
        error_message: str,
        component: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry:
        """Log an error."""
        full_details = details or {}
        full_details["error_message"] = error_message

        return self.log_action(
            action_type=ActionType.ERROR_OCCURRED,
            actor=component,
            status=ActionStatus.FAILED,
            details=full_details,
        )

    def get_audit_trail_for_item(self, item_id: str) -> List[AuditEntry]:
        """Get all audit entries related to a specific item."""
        return [e for e in self.entries if e.target_id == item_id and e.target_type == "item"]

    def get_audit_trail_for_plan(self, plan_id: str) -> List[AuditEntry]:
        """Get all audit entries related to a specific plan."""
        return [e for e in self.entries if e.target_id == plan_id and e.target_type == "plan"]

    def get_entries_by_action_type(self, action_type: ActionType, limit: int = 100) -> List[AuditEntry]:
        """Get entries filtered by action type."""
        return [e for e in self.entries if e.action_type == action_type][:limit]

    def get_entries_by_actor(self, actor: str, limit: int = 100) -> List[AuditEntry]:
        """Get entries filtered by actor."""
        return [e for e in self.entries if e.actor == actor][:limit]

    def generate_audit_report(self, hours: int = 24) -> str:
        """
        Generate an audit report for recent actions.

        Args:
            hours: Include actions from the last N hours

        Returns:
            Markdown formatted audit report
        """
        from datetime import timedelta

        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_entries = [e for e in self.entries if e.timestamp >= cutoff_time]

        lines = [
            f"# Audit Report",
            "",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Period: Last {hours} hours",
            "",
            f"## Summary",
            "",
            f"- Total Actions: {len(recent_entries)}",
            f"- Successful: {sum(1 for e in recent_entries if e.status == ActionStatus.SUCCESS)}",
            f"- Failed: {sum(1 for e in recent_entries if e.status == ActionStatus.FAILED)}",
            "",
        ]

        # Group by action type
        by_action = {}
        for entry in recent_entries:
            action = entry.action_type.value
            if action not in by_action:
                by_action[action] = []
            by_action[action].append(entry)

        lines.append("## Actions by Type")
        lines.append("")

        for action_type in sorted(by_action.keys()):
            entries = by_action[action_type]
            lines.append(f"### {action_type.replace('_', ' ').title()} ({len(entries)})")
            lines.append("")

            for entry in entries[-5:]:  # Last 5 of each type
                lines.append(f"- {entry.to_markdown_line()}")

            lines.append("")

        return "\n".join(lines)

    def save_audit_report(self, hours: int = 24) -> str:
        """Save audit report to disk."""
        report = self.generate_audit_report(hours)

        report_path = self.logs_dir / f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        report_path.write_text(report, encoding='utf-8')

        return str(report_path)

    def _persist_entry(self, entry: AuditEntry):
        """Save a single entry to disk."""
        # Save as line-appended JSON for streaming reads
        json_log_path = self.logs_dir / "audit.jsonl"
        json_log_path.write_text(
            json_log_path.read_text(encoding='utf-8') if json_log_path.exists() else ""
            + json.dumps(entry.to_dict(), default=str) + "\n",
            encoding='utf-8'
        )

    def _load_existing_logs(self):
        """Load existing audit logs from disk."""
        json_log_path = self.logs_dir / "audit.jsonl"

        if not json_log_path.exists():
            return

        try:
            with open(json_log_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        data = json.loads(line)
                        entry = AuditEntry(
                            action_type=ActionType(data['action_type']),
                            actor=data['actor'],
                            target_id=data.get('target_id'),
                            target_type=data.get('target_type'),
                            status=ActionStatus(data['status']),
                            details=data.get('details'),
                        )
                        entry.timestamp = datetime.fromisoformat(data['timestamp'])
                        entry.metadata = data.get('metadata', {})
                        self.entries.append(entry)
        except Exception as e:
            print(f"Error loading audit logs: {e}")

    def generate_action_summary(self) -> Dict[str, Any]:
        """Generate summary statistics of all actions."""
        return {
            "total_entries": len(self.entries),
            "by_action_type": {
                action.value: len([e for e in self.entries if e.action_type == action])
                for action in ActionType
            },
            "by_status": {
                status.value: len([e for e in self.entries if e.status == status])
                for status in ActionStatus
            },
            "by_actor": {
                actor: len([e for e in self.entries if e.actor == actor])
                for actor in set(e.actor for e in self.entries)
            },
            "first_entry": self.entries[0].timestamp.isoformat() if self.entries else None,
            "last_entry": self.entries[-1].timestamp.isoformat() if self.entries else None,
        }
