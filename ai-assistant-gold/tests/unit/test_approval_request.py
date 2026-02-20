"""
Unit tests for the ApprovalRequest data model
"""

import pytest
from datetime import datetime, timedelta
import time
from src.ai_assistant_silver.models.approval_request import ApprovalRequest, ApprovalStatus


class TestApprovalRequestCreation:
    """Test ApprovalRequest model creation"""

    def test_create_approval_request_with_required_fields(self):
        """Test creating an approval request with required fields"""
        request = ApprovalRequest(
            title="Approve Email",
            description="Request to send follow-up email",
            action_type="send_email",
            requested_by="AI_Assistant"
        )

        assert request.title == "Approve Email"
        assert request.description == "Request to send follow-up email"
        assert request.action_type == "send_email"
        assert request.requested_by == "AI_Assistant"
        assert request.status == ApprovalStatus.PENDING
        assert request.priority == 1

    def test_approval_request_auto_sets_expiration(self):
        """Test that approval request automatically sets expiration time"""
        request = ApprovalRequest(
            title="Test",
            description="Test description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=24
        )

        assert request.expires_at is not None
        # Check that expiration is approximately 24 hours from now
        time_diff = (request.expires_at - request.created_at).total_seconds() / 3600
        assert 23.9 < time_diff < 24.1

    def test_approval_request_custom_expiration(self):
        """Test custom expiration duration"""
        request = ApprovalRequest(
            title="Test",
            description="Test description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=48
        )

        time_diff = (request.expires_at - request.created_at).total_seconds() / 3600
        assert 47.9 < time_diff < 48.1

    def test_approval_request_with_all_fields(self):
        """Test creating approval request with all fields"""
        request = ApprovalRequest(
            title="Complete Request",
            description="Complete description",
            action_type="linkedin_post",
            action_details={"content": "Post content", "timestamp": "2026-01-25"},
            requested_by="AI_Assistant",
            priority=4,
            tags=["urgent", "linkedin"],
            metadata={"campaign": "Q1"}
        )

        assert request.title == "Complete Request"
        assert request.action_details == {"content": "Post content", "timestamp": "2026-01-25"}
        assert request.priority == 4
        assert request.tags == ["urgent", "linkedin"]


class TestApprovalRequestValidation:
    """Test ApprovalRequest validation"""

    def test_title_cannot_be_empty(self):
        """Test that title cannot be empty"""
        with pytest.raises(ValueError):
            ApprovalRequest(
                title="",
                description="Description",
                action_type="test",
                requested_by="system"
            )

    def test_priority_must_be_1_to_5(self):
        """Test priority constraints"""
        for priority in [1, 2, 3, 4, 5]:
            request = ApprovalRequest(
                title="Test",
                description="Description",
                action_type="test",
                requested_by="system",
                priority=priority
            )
            assert request.priority == priority

        with pytest.raises(ValueError):
            ApprovalRequest(
                title="Test",
                description="Description",
                action_type="test",
                requested_by="system",
                priority=0
            )

    def test_expiration_duration_constraints(self):
        """Test expiration duration constraints"""
        # Valid: 1 hour
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=1
        )
        assert request.expiration_duration_hours == 1

        # Valid: 168 hours (1 week)
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=168
        )
        assert request.expiration_duration_hours == 168

        # Invalid: 0 hours
        with pytest.raises(ValueError):
            ApprovalRequest(
                title="Test",
                description="Description",
                action_type="test",
                requested_by="system",
                expiration_duration_hours=0
            )

        # Invalid: 169 hours
        with pytest.raises(ValueError):
            ApprovalRequest(
                title="Test",
                description="Description",
                action_type="test",
                requested_by="system",
                expiration_duration_hours=169
            )


class TestApprovalRequestMethods:
    """Test ApprovalRequest methods"""

    def test_submit_for_approval(self):
        """Test submitting a request for approval"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        assert request.submitted_at is None

        request.submit_for_approval()

        assert request.submitted_at is not None
        assert request.status == ApprovalStatus.PENDING

    def test_approve_request(self):
        """Test approving a request"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.approve("human_user")

        assert request.status == ApprovalStatus.APPROVED
        assert request.approved_by == "human_user"
        assert request.responded_at is not None

    def test_approve_requires_pending_status(self):
        """Test that only pending requests can be approved"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.approve("user")
        # Try to approve again
        with pytest.raises(ValueError):
            request.approve("user2")

    def test_reject_request(self):
        """Test rejecting a request"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.reject("Not appropriate for publishing", "human_user")

        assert request.status == ApprovalStatus.REJECTED
        assert request.rejection_reason == "Not appropriate for publishing"
        assert request.responded_at is not None

    def test_reject_requires_pending_status(self):
        """Test that only pending requests can be rejected"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.reject("Not appropriate")
        # Try to reject again
        with pytest.raises(ValueError):
            request.reject("Another reason")

    def test_cancel_request(self):
        """Test canceling a request"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.cancel()

        assert request.status == ApprovalStatus.CANCELLED

    def test_cancel_prevents_approved_from_canceling(self):
        """Test that approved requests cannot be canceled"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.approve("user")

        with pytest.raises(ValueError):
            request.cancel()


class TestApprovalRequestExpiration:
    """Test approval request expiration logic"""

    def test_is_expired_false_when_not_expired(self):
        """Test is_expired returns False for non-expired requests"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=24
        )

        assert request.is_expired() is False

    def test_is_expired_true_when_expired(self):
        """Test is_expired returns True for expired requests"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=1
        )

        # Manually set expires_at to the past
        request.expires_at = datetime.now() - timedelta(hours=1)

        assert request.is_expired() is True

    def test_is_active_true_for_pending(self):
        """Test is_active returns True for pending non-expired requests"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=24
        )

        assert request.is_active() is True

    def test_is_active_false_for_approved(self):
        """Test is_active returns False for approved requests"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.approve("user")

        assert request.is_active() is False

    def test_is_active_false_for_expired(self):
        """Test is_active returns False for expired requests"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=1
        )

        request.expires_at = datetime.now() - timedelta(hours=1)

        assert request.is_active() is False

    def test_get_time_remaining(self):
        """Test get_time_remaining returns correct time delta"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=24
        )

        remaining = request.get_time_remaining()

        assert remaining is not None
        # Should be approximately 24 hours
        total_seconds = remaining.total_seconds()
        hours = total_seconds / 3600
        assert 23.9 < hours < 24.1

    def test_get_time_remaining_none_for_expired(self):
        """Test get_time_remaining returns None for expired requests"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=1
        )

        request.expires_at = datetime.now() - timedelta(hours=1)

        assert request.get_time_remaining() is None

    def test_cannot_approve_expired_request(self):
        """Test that expired requests cannot be approved"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system",
            expiration_duration_hours=1
        )

        request.expires_at = datetime.now() - timedelta(hours=1)

        with pytest.raises(ValueError):
            request.approve("user")

        assert request.status == ApprovalStatus.EXPIRED


class TestApprovalRequestWorkflow:
    """Test complete approval request workflows"""

    def test_complete_approval_workflow(self):
        """Test a complete approval workflow from creation to approval"""
        request = ApprovalRequest(
            title="LinkedIn Post",
            description="Request to publish LinkedIn post",
            action_type="linkedin_post",
            action_details={"content": "Test post"},
            requested_by="AI_Assistant",
            priority=3
        )

        # Initial state
        assert request.status == ApprovalStatus.PENDING

        # Submit for approval
        request.submit_for_approval()
        assert request.submitted_at is not None

        # Approve
        request.approve("human_user")
        assert request.status == ApprovalStatus.APPROVED
        assert request.approved_by == "human_user"

    def test_approval_rejection_workflow(self):
        """Test approval workflow with rejection"""
        request = ApprovalRequest(
            title="Risky Post",
            description="Request to publish",
            action_type="linkedin_post",
            requested_by="AI_Assistant"
        )

        request.submit_for_approval()
        request.reject("Content is not appropriate", "human_user")

        assert request.status == ApprovalStatus.REJECTED
        assert request.rejection_reason == "Content is not appropriate"

    def test_request_cancellation_workflow(self):
        """Test canceling a pending request"""
        request = ApprovalRequest(
            title="Test",
            description="Description",
            action_type="test",
            requested_by="system"
        )

        request.cancel()

        assert request.status == ApprovalStatus.CANCELLED
