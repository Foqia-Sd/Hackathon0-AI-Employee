"""
ApprovalRequest data model with validation for the Silver-tier Functional AI Assistant
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
import uuid


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class ApprovalRequest(BaseModel):
    """
    Represents an approval request for actions that require human approval.

    This model handles the workflow for requesting, tracking, and managing
    approvals for external actions in the AI assistant system.
    """
    # Unique identifier
    id: str = Field(default_factory=lambda: str(str(uuid.uuid4())), description="Unique identifier for the approval request")

    # Request details
    title: str = Field(..., min_length=1, max_length=200, description="Title of the approval request")
    description: str = Field(..., min_length=1, max_length=5000, description="Detailed description of what needs approval")

    # Action to be approved
    action_type: str = Field(..., min_length=1, max_length=100, description="Type of action requiring approval")
    action_details: Dict[str, str] = Field(default={}, description="Details about the action to be approved")

    # Status and timestamps
    status: ApprovalStatus = Field(default=ApprovalStatus.PENDING, description="Current status of the approval request")
    created_at: datetime = Field(default_factory=datetime.now, description="When the request was created")
    updated_at: datetime = Field(default_factory=datetime.now, description="When the request was last updated")
    submitted_at: Optional[datetime] = Field(None, description="When the request was submitted for approval")
    responded_at: Optional[datetime] = Field(None, description="When the request was responded to")

    # Approval details
    requested_by: str = Field(..., min_length=1, max_length=100, description="Entity requesting approval")
    approved_by: Optional[str] = Field(None, max_length=100, description="Entity that approved the request")
    rejection_reason: Optional[str] = Field(None, max_length=1000, description="Reason for rejection if rejected")

    # Expiration
    expires_at: Optional[datetime] = Field(None, description="When the request expires if not responded to")
    expiration_duration_hours: int = Field(default=24, ge=1, le=168, description="Hours until expiration (1-168)")  # 1 hour to 1 week

    # Metadata
    priority: int = Field(default=1, ge=1, le=5, description="Priority level (1-5, higher is more urgent)")
    tags: List[str] = Field(default=[], description="Tags for categorization and search")
    metadata: Dict[str, str] = Field(default={}, description="Additional metadata")

    def __init__(self, **data):
        super().__init__(**data)
        # Set expiration time if not already set
        if not self.expires_at and self.expiration_duration_hours:
            self.expires_at = self.created_at + timedelta(hours=self.expiration_duration_hours)

    def submit_for_approval(self):
        """Submit the request for approval."""
        if self.status != ApprovalStatus.PENDING:
            raise ValueError("Request must be in pending status to submit for approval")

        self.status = ApprovalStatus.PENDING
        self.submitted_at = datetime.now()
        self.updated_at = datetime.now()

        # Recalculate expiration time
        self.expires_at = self.submitted_at + timedelta(hours=self.expiration_duration_hours)

    def approve(self, approver: str):
        """Approve the request."""
        if self.status != ApprovalStatus.PENDING:
            raise ValueError("Request must be pending to approve")

        # Check if expired
        if self.is_expired():
            self.status = ApprovalStatus.EXPIRED
            self.updated_at = datetime.now()
            raise ValueError("Request has expired and cannot be approved")

        self.status = ApprovalStatus.APPROVED
        self.approved_by = approver
        self.responded_at = datetime.now()
        self.updated_at = datetime.now()

    def reject(self, reason: str, approver: str = ""):
        """Reject the request."""
        if self.status != ApprovalStatus.PENDING:
            raise ValueError("Request must be pending to reject")

        # Check if expired
        if self.is_expired():
            self.status = ApprovalStatus.EXPIRED
            self.updated_at = datetime.now()
            raise ValueError("Request has expired and cannot be rejected")

        self.status = ApprovalStatus.REJECTED
        self.rejection_reason = reason
        if approver:
            self.approved_by = approver  # Using same field to track who responded
        self.responded_at = datetime.now()
        self.updated_at = datetime.now()

    def cancel(self):
        """Cancel the approval request."""
        if self.status in [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.EXPIRED]:
            raise ValueError("Cannot cancel an approval request that has already been processed")

        self.status = ApprovalStatus.CANCELLED
        self.updated_at = datetime.now()

    def is_expired(self) -> bool:
        """Check if the approval request has expired."""
        if not self.expires_at:
            return False
        return datetime.now() > self.expires_at

    def is_active(self) -> bool:
        """Check if the approval request is still active (not processed)."""
        return self.status in [ApprovalStatus.PENDING] and not self.is_expired()

    def get_time_remaining(self) -> Optional[timedelta]:
        """Get the time remaining before expiration."""
        if not self.expires_at or self.is_expired():
            return None
        return self.expires_at - datetime.now()


# Example usage:
if __name__ == "__main__":
    # Create a sample approval request
    sample_request = ApprovalRequest(
        title="LinkedIn Post Publication",
        description="Request to publish business post about Q1 strategy",
        action_type="linkedin_post",
        action_details={
            "post_content": "Our Q1 strategy focuses on...",
            "scheduled_time": "2026-01-25T10:00:00Z",
            "target_audience": "business professionals"
        },
        requested_by="AI_Assistant",
        priority=3
    )

    print(f"Created approval request: {sample_request.title}")
    print(f"Status: {sample_request.status}")
    print(f"Expires at: {sample_request.expires_at}")

    # Submit for approval
    sample_request.submit_for_approval()
    print(f"After submission: {sample_request.status}")

    # Approve the request
    try:
        sample_request.approve("Human_User")
        print(f"After approval: {sample_request.status}")
    except ValueError as e:
        print(f"Error: {e}")