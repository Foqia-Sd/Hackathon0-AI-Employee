"""
UserAction data model for audit trails in the Silver-tier Functional AI Assistant
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import uuid


class ActionType(str, Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    APPROVE = "approve"
    REJECT = "reject"
    EXECUTE = "execute"
    MOVE_ITEM = "move_item"
    CHANGE_STATUS = "change_status"
    LOGIN = "login"
    LOGOUT = "logout"


class UserAction(BaseModel):
    """
    Represents a user action for audit trail purposes.

    This model captures all user interactions with the system for security,
    compliance, and debugging purposes.
    """
    # Unique identifier
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier for the user action")

    # Action details
    action_type: ActionType = Field(..., description="Type of action performed")
    action_target: str = Field(..., min_length=1, max_length=200, description="Target of the action (e.g., item ID, plan ID)")
    action_description: str = Field(..., min_length=1, max_length=1000, description="Description of what was done")

    # Actor information
    user_id: str = Field(..., min_length=1, max_length=200, description="ID of the user who performed the action")
    user_role: str = Field(default="user", min_length=1, max_length=50, description="Role of the user")

    # Timestamps
    timestamp: datetime = Field(default_factory=datetime.now, description="When the action occurred")
    duration_ms: Optional[int] = Field(None, ge=0, description="Duration of the action in milliseconds")

    # Context information
    source_ip: Optional[str] = Field(None, description="IP address of the request")
    user_agent: Optional[str] = Field(None, max_length=500, description="User agent string")
    session_id: Optional[str] = Field(None, max_length=200, description="Session identifier")

    # Action details
    old_values: Dict[str, Any] = Field(default={}, description="Previous values before the action")
    new_values: Dict[str, Any] = Field(default={}, description="New values after the action")
    metadata: Dict[str, str] = Field(default={}, description="Additional metadata about the action")

    # Security and validation
    is_successful: bool = Field(default=True, description="Whether the action was successful")
    error_message: Optional[str] = Field(None, max_length=1000, description="Error message if action failed")

    def mark_failure(self, error_msg: str):
        """Mark the action as failed with an error message."""
        self.is_successful = False
        self.error_message = error_msg
        self.duration_ms = int((datetime.now() - self.timestamp).total_seconds() * 1000)

    def record_changes(self, old_vals: Dict[str, Any], new_vals: Dict[str, Any]):
        """Record the changes made during the action."""
        self.old_values = old_vals
        self.new_values = new_vals

    def calculate_duration(self):
        """Calculate the duration of the action."""
        if not self.duration_ms:
            self.duration_ms = int((datetime.now() - self.timestamp).total_seconds() * 1000)


class AuditTrail(BaseModel):
    """
    Container for multiple user actions forming an audit trail.
    """
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier for the audit trail")
    created_at: datetime = Field(default_factory=datetime.now, description="When the audit trail was created")
    actions: List[UserAction] = Field(default=[], description="List of user actions in the trail")

    def add_action(self, action: UserAction):
        """Add an action to the audit trail."""
        self.actions.append(action)

    def filter_by_user(self, user_id: str) -> List[UserAction]:
        """Filter actions by user ID."""
        return [action for action in self.actions if action.user_id == user_id]

    def filter_by_type(self, action_type: ActionType) -> List[UserAction]:
        """Filter actions by action type."""
        return [action for action in self.actions if action.action_type == action_type]

    def filter_by_date_range(self, start_date: datetime, end_date: datetime) -> List[UserAction]:
        """Filter actions by date range."""
        return [action for action in self.actions if start_date <= action.timestamp <= end_date]

    def get_actions_for_target(self, target: str) -> List[UserAction]:
        """Get all actions related to a specific target."""
        return [action for action in self.actions if action.action_target == target]


# Example usage:
if __name__ == "__main__":
    # Create a sample user action
    sample_action = UserAction(
        action_type=ActionType.UPDATE,
        action_target="item_12345",
        action_description="Updated item status from inbox to needs_action",
        user_id="user_67890",
        user_role="admin",
        source_ip="192.168.1.100",
        user_agent="Mozilla/5.0...",
        session_id="sess_abc123",
        old_values={"status": "inbox"},
        new_values={"status": "needs_action"},
        metadata={"source": "cli_command", "command": "move_item"}
    )

    print(f"Created user action: {sample_action.action_type.value} on {sample_action.action_target}")
    print(f"User: {sample_action.user_id}")
    print(f"Timestamp: {sample_action.timestamp}")

    # Create an audit trail and add the action
    audit_trail = AuditTrail()
    audit_trail.add_action(sample_action)

    print(f"Audit trail contains {len(audit_trail.actions)} actions")