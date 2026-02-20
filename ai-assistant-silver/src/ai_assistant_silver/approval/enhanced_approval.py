"""
Enhanced approval workflow for scheduled external actions for the Silver-tier Functional AI Assistant
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
import uuid
import json
from pathlib import Path
import asyncio

from ..models import Item, CategoryType
from ..vault_manager import VaultManager
from ..skills.scheduler import TaskScheduler, ScheduledTask
from ..mcp.gmail_connector import GmailMCPConnector


class ApprovalStatus(Enum):
    """Status of an approval request."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class ActionType(Enum):
    """Type of action requiring approval."""
    EMAIL_SEND = "email_send"
    LINKEDIN_POST = "linkedin_post"
    SCHEDULED_TASK = "scheduled_task"
    EXTERNAL_API_CALL = "external_api_call"
    FILE_ACCESS = "file_access"


class ApprovalRequest:
    """Represents an approval request for an external action."""

    def __init__(self,
                 action_type: ActionType,
                 action_details: Dict[str, Any],
                 requested_by: str = "AI_Assistant",
                 priority: int = 1,
                 expiration_hours: int = 24,
                 tags: List[str] = None):
        self.id = str(uuid.uuid4())
        self.action_type = action_type
        self.action_details = action_details
        self.requested_by = requested_by
        self.priority = priority  # 1-5 scale
        self.requested_at = datetime.now()
        self.expires_at = self.requested_at + timedelta(hours=expiration_hours)
        self.status = ApprovalStatus.PENDING
        self.approved_by = None
        self.approved_at = None
        self.rejected_by = None
        self.rejected_at = None
        self.rejection_reason = None
        self.tags = tags or []
        self.notification_sent = False
        self.escalated_to_level = {}  # Track which escalation levels have been triggered


class EnhancedApprovalWorkflow:
    """
    Enhanced approval workflow for scheduled external actions.
    Integrates with scheduler and various MCP connectors.
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault_manager = vault_manager
        self.gmail_connector = None  # Will be set later if needed
        self.pending_approvals: Dict[str, ApprovalRequest] = {}
        self.completed_approvals: Dict[str, ApprovalRequest] = {}

        # Load any persisted approval requests
        self._load_persisted_approvals()

    def set_gmail_connector(self, gmail_connector: GmailMCPConnector):
        """Set the Gmail connector for notification capabilities."""
        self.gmail_connector = gmail_connector

    def request_approval(self,
                        action_type: ActionType,
                        action_details: Dict[str, Any],
                        requested_by: str = "AI_Assistant",
                        priority: int = 1,
                        expiration_hours: int = 24,
                        tags: List[str] = None,
                        notify_approvers: bool = True) -> str:
        """
        Request approval for an external action.

        Args:
            action_type: Type of action requiring approval
            action_details: Details about the action
            requested_by: Entity requesting the approval
            priority: Priority of the request (1-5)
            expiration_hours: Hours until request expires
            tags: Tags for categorizing the request
            notify_approvers: Whether to notify approvers

        Returns:
            Approval request ID
        """
        approval_request = ApprovalRequest(
            action_type=action_type,
            action_details=action_details,
            requested_by=requested_by,
            priority=priority,
            expiration_hours=expiration_hours,
            tags=tags or []
        )

        # Store the approval request
        self.pending_approvals[approval_request.id] = approval_request

        # Save to vault
        self._save_approval_request(approval_request)

        # Notify approvers if requested
        if notify_approvers:
            self._notify_approvers(approval_request)

        return approval_request.id

    def approve_request(self, request_id: str, approved_by: str = "human_user") -> bool:
        """
        Approve an approval request.

        Args:
            request_id: ID of the request to approve
            approved_by: Who approved the request

        Returns:
            True if successful, False otherwise
        """
        if request_id not in self.pending_approvals:
            return False

        request = self.pending_approvals[request_id]
        request.status = ApprovalStatus.APPROVED
        request.approved_by = approved_by
        request.approved_at = datetime.now()

        # Move from pending to completed
        self.completed_approvals[request_id] = request
        del self.pending_approvals[request_id]

        # Save updated request
        self._save_approval_request(request)

        # Execute the action if it's approved
        self._execute_approved_action(request)

        return True

    def reject_request(self, request_id: str, rejection_reason: str = "", rejected_by: str = "human_user") -> bool:
        """
        Reject an approval request.

        Args:
            request_id: ID of the request to reject
            rejection_reason: Reason for rejection
            rejected_by: Who rejected the request

        Returns:
            True if successful, False otherwise
        """
        if request_id not in self.pending_approvals:
            return False

        request = self.pending_approvals[request_id]
        request.status = ApprovalStatus.REJECTED
        request.rejected_by = rejected_by
        request.rejected_at = datetime.now()
        request.rejection_reason = rejection_reason

        # Move from pending to completed
        self.completed_approvals[request_id] = request
        del self.pending_approvals[request_id]

        # Save updated request
        self._save_approval_request(request)

        return True

    def cancel_request(self, request_id: str) -> bool:
        """
        Cancel a pending approval request.

        Args:
            request_id: ID of the request to cancel

        Returns:
            True if successful, False otherwise
        """
        if request_id not in self.pending_approvals:
            return False

        request = self.pending_approvals[request_id]
        request.status = ApprovalStatus.CANCELLED

        # Move from pending to completed
        self.completed_approvals[request_id] = request
        del self.pending_approvals[request_id]

        # Save updated request
        self._save_approval_request(request)

        return True

    def expire_old_requests(self):
        """Expire any requests that have passed their expiration time."""
        now = datetime.now()
        expired_ids = []

        for request_id, request in self.pending_approvals.items():
            if now > request.expires_at:
                request.status = ApprovalStatus.EXPIRED
                self.completed_approvals[request_id] = request
                expired_ids.append(request_id)

        # Remove expired requests from pending
        for request_id in expired_ids:
            del self.pending_approvals[request_id]
            # Save the updated status
            self._save_approval_request(self.completed_approvals[request_id])

    def get_pending_requests(self) -> List[ApprovalRequest]:
        """Get all pending approval requests."""
        self.expire_old_requests()  # Clean up expired requests
        return list(self.pending_approvals.values())

    def get_request_by_id(self, request_id: str) -> Optional[ApprovalRequest]:
        """Get an approval request by its ID."""
        self.expire_old_requests()  # Clean up expired requests

        # Check both pending and completed requests
        if request_id in self.pending_approvals:
            return self.pending_approvals[request_id]
        elif request_id in self.completed_approvals:
            return self.completed_approvals[request_id]

        return None

    def get_requests_by_status(self, status: ApprovalStatus) -> List[ApprovalRequest]:
        """Get all requests with a specific status."""
        self.expire_old_requests()  # Clean up expired requests

        all_requests = {**self.pending_approvals, **self.completed_approvals}
        return [req for req in all_requests.values() if req.status == status]

    def get_requests_by_type(self, action_type: ActionType) -> List[ApprovalRequest]:
        """Get all requests of a specific action type."""
        self.expire_old_requests()  # Clean up expired requests

        all_requests = {**self.pending_approvals, **self.completed_approvals}
        return [req for req in all_requests.values() if req.action_type == action_type]

    def get_requests_by_tag(self, tag: str) -> List[ApprovalRequest]:
        """Get all requests with a specific tag."""
        self.expire_old_requests()  # Clean up expired requests

        all_requests = {**self.pending_approvals, **self.completed_approvals}
        return [req for req in all_requests.values() if tag in req.tags]

    def _execute_approved_action(self, request: ApprovalRequest):
        """
        Execute the action that was approved.

        Args:
            request: The approved approval request
        """
        try:
            if request.action_type == ActionType.EMAIL_SEND:
                self._execute_email_action(request)
            elif request.action_type == ActionType.LINKEDIN_POST:
                self._execute_linkedin_action(request)
            elif request.action_type == ActionType.SCHEDULED_TASK:
                self._execute_scheduled_task_action(request)
            elif request.action_type == ActionType.EXTERNAL_API_CALL:
                self._execute_external_api_action(request)
            elif request.action_type == ActionType.FILE_ACCESS:
                self._execute_file_access_action(request)
        except Exception as e:
            # Log the error but don't fail the approval process
            print(f"Error executing approved action {request.id}: {e}")

    def _execute_email_action(self, request: ApprovalRequest):
        """Execute an approved email sending action."""
        if not self.gmail_connector:
            print("Gmail connector not available to send email")
            return

        details = request.action_details
        response = self.gmail_connector.send_email(
            to=details.get('to', ''),
            subject=details.get('subject', ''),
            body=details.get('body', ''),
            sender=details.get('sender'),
            cc=details.get('cc'),
            bcc=details.get('bcc'),
            html=details.get('html', False)
        )

        # Log the result
        result = {
            "action": "email_send",
            "request_id": request.id,
            "success": response.success,
            "message_id": response.message_id,
            "timestamp": datetime.now().isoformat()
        }

        self._log_action_result(result)

    def _execute_linkedin_action(self, request: ApprovalRequest):
        """Execute an approved LinkedIn post action."""
        # This would integrate with the LinkedIn connector
        # For now, we'll just log that the action should be executed
        result = {
            "action": "linkedin_post",
            "request_id": request.id,
            "details": request.action_details,
            "status": "executed_placeholder",
            "timestamp": datetime.now().isoformat()
        }

        self._log_action_result(result)

    def _execute_scheduled_task_action(self, request: ApprovalRequest):
        """Execute an approved scheduled task action."""
        # This would integrate with the scheduler
        # For now, we'll just log that the action should be executed
        result = {
            "action": "scheduled_task",
            "request_id": request.id,
            "details": request.action_details,
            "status": "executed_placeholder",
            "timestamp": datetime.now().isoformat()
        }

        self._log_action_result(result)

    def _execute_external_api_action(self, request: ApprovalRequest):
        """Execute an approved external API call action."""
        result = {
            "action": "external_api_call",
            "request_id": request.id,
            "details": request.action_details,
            "status": "executed_placeholder",
            "timestamp": datetime.now().isoformat()
        }

        self._log_action_result(result)

    def _execute_file_access_action(self, request: ApprovalRequest):
        """Execute an approved file access action."""
        result = {
            "action": "file_access",
            "request_id": request.id,
            "details": request.action_details,
            "status": "executed_placeholder",
            "timestamp": datetime.now().isoformat()
        }

        self._log_action_result(result)

    def _notify_approvers(self, request: ApprovalRequest):
        """Notify approvers about a new approval request."""
        # For now, we'll just log the notification
        # In a real implementation, this would send notifications via email, Slack, etc.
        notification = {
            "request_id": request.id,
            "action_type": request.action_type.value,
            "requested_by": request.requested_by,
            "priority": request.priority,
            "summary": self._get_request_summary(request),
            "expires_at": request.expires_at.isoformat(),
            "timestamp": datetime.now().isoformat()
        }

        # Mark as notification sent
        request.notification_sent = True

        # Save notification to vault
        item = Item(
            content=json.dumps(notification, indent=2),
            title=f"Approval Notification: {request.action_type.value}",
            source="enhanced_approval_workflow",
            category=CategoryType.BUSINESS
        )
        item.tags.extend(["approval", "notification"] + request.tags)

        self.vault_manager.save_item(item, "notifications")

    def _get_request_summary(self, request: ApprovalRequest) -> str:
        """Get a summary of the approval request."""
        if request.action_type == ActionType.EMAIL_SEND:
            return f"Email to {request.action_details.get('to', 'unknown')} - {request.action_details.get('subject', 'No subject')}"
        elif request.action_type == ActionType.LINKEDIN_POST:
            return f"LinkedIn post: {request.action_details.get('content', '')[:50]}..."
        elif request.action_type == ActionType.SCHEDULED_TASK:
            return f"Scheduled task: {request.action_details.get('name', 'Unnamed task')}"
        else:
            return f"{request.action_type.value} action"

    def _save_approval_request(self, request: ApprovalRequest):
        """Save an approval request to the vault."""
        item = Item(
            content=self._serialize_approval_request(request),
            title=f"Approval Request: {request.action_type.value}",
            source="enhanced_approval_workflow",
            category=CategoryType.BUSINESS
        )
        item.tags.extend(["approval", "request"] + request.tags)

        # Save to the approvals directory in the vault
        self.vault_manager.save_item(item, "approvals")

    def _serialize_approval_request(self, request: ApprovalRequest) -> str:
        """Serialize an approval request to a string format."""
        request_dict = {
            "id": request.id,
            "action_type": request.action_type.value,
            "action_details": request.action_details,
            "requested_by": request.requested_by,
            "priority": request.priority,
            "requested_at": request.requested_at.isoformat(),
            "expires_at": request.expires_at.isoformat(),
            "status": request.status.value,
            "approved_by": request.approved_by,
            "approved_at": request.approved_at.isoformat() if request.approved_at else None,
            "rejected_by": request.rejected_by,
            "rejected_at": request.rejected_at.isoformat() if request.rejected_at else None,
            "rejection_reason": request.rejection_reason,
            "tags": request.tags,
            "notification_sent": request.notification_sent
        }
        return json.dumps(request_dict, indent=2)

    def _deserialize_approval_request(self, content: str) -> ApprovalRequest:
        """Deserialize a string representation to an ApprovalRequest object."""
        try:
            data = json.loads(content)

            # Create a basic request
            request = ApprovalRequest(
                action_type=ActionType(data["action_type"]),
                action_details=data["action_details"],
                requested_by=data["requested_by"],
                priority=data["priority"],
                expiration_hours=int((datetime.fromisoformat(data["expires_at"]) - datetime.fromisoformat(data["requested_at"])).total_seconds() / 3600),
                tags=data.get("tags", [])
            )

            # Restore other attributes
            request.id = data["id"]
            request.requested_at = datetime.fromisoformat(data["requested_at"])
            request.expires_at = datetime.fromisoformat(data["expires_at"])
            request.status = ApprovalStatus(data["status"])
            request.approved_by = data.get("approved_by")
            if data.get("approved_at"):
                request.approved_at = datetime.fromisoformat(data["approved_at"])
            request.rejected_by = data.get("rejected_by")
            if data.get("rejected_at"):
                request.rejected_at = datetime.fromisoformat(data["rejected_at"])
            request.rejection_reason = data.get("rejection_reason")
            request.notification_sent = data.get("notification_sent", False)

            return request
        except Exception as e:
            raise ValueError(f"Could not deserialize approval request: {str(e)}")

    def _load_persisted_approvals(self):
        """Load any persisted approval requests from the vault."""
        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        request = self._deserialize_approval_request(content)

                        # Put in appropriate bucket based on status
                        if request.status == ApprovalStatus.PENDING:
                            # Check if it's expired
                            if datetime.now() > request.expires_at:
                                request.status = ApprovalStatus.EXPIRED
                                self.completed_approvals[request.id] = request
                            else:
                                self.pending_approvals[request.id] = request
                        else:
                            self.completed_approvals[request.id] = request
                except Exception as e:
                    print(f"Error loading persisted approval from {file_path}: {e}")

    def _log_action_result(self, result: Dict[str, Any]):
        """Log the result of an executed action."""
        item = Item(
            content=json.dumps(result, indent=2),
            title=f"Action Result: {result['action']}",
            source="enhanced_approval_workflow",
            category=CategoryType.BUSINESS
        )
        item.tags.append("action-result")

        # Save to the results directory in the vault
        self.vault_manager.save_item(item, "action_results")

    def get_approval_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about approval requests.

        Returns:
            Dictionary with approval statistics
        """
        all_requests = {**self.pending_approvals, **self.completed_approvals}

        stats = {
            "total_requests": len(all_requests),
            "pending_requests": len(self.pending_approvals),
            "approved_requests": len([r for r in self.completed_approvals.values() if r.status == ApprovalStatus.APPROVED]),
            "rejected_requests": len([r for r in self.completed_approvals.values() if r.status == ApprovalStatus.REJECTED]),
            "expired_requests": len([r for r in self.completed_approvals.values() if r.status == ApprovalStatus.EXPIRED]),
            "cancelled_requests": len([r for r in self.completed_approvals.values() if r.status == ApprovalStatus.CANCELLED]),
            "approval_rate": 0,
            "average_response_time": 0
        }

        if stats["total_requests"] > 0:
            stats["approval_rate"] = stats["approved_requests"] / stats["total_requests"]

        # Calculate average response time for completed requests
        completed_requests = [r for r in self.completed_approvals.values()
                            if r.status in [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]]

        if completed_requests:
            response_times = []
            for request in completed_requests:
                if request.status == ApprovalStatus.APPROVED and request.approved_at:
                    response_time = (request.approved_at - request.requested_at).total_seconds()
                    response_times.append(response_time)
                elif request.status == ApprovalStatus.REJECTED and request.rejected_at:
                    response_time = (request.rejected_at - request.requested_at).total_seconds()
                    response_times.append(response_time)

            if response_times:
                stats["average_response_time"] = sum(response_times) / len(response_times) / 3600  # Convert to hours

        return stats

    def assess_risk_level(self, action_type: ActionType, action_details: Dict[str, Any]) -> str:
        """
        Assess the risk level of an action.

        Args:
            action_type: Type of action
            action_details: Details about the action

        Returns:
            Risk level ('low', 'medium', 'high')
        """
        # Default to medium risk
        risk_level = "medium"

        if action_type == ActionType.EMAIL_SEND:
            # Assess email risk based on recipients, content, etc.
            to_address = action_details.get('to', '')
            subject = action_details.get('subject', '')
            body = action_details.get('body', '')

            # Low risk if sending to known contacts or internal domains
            internal_domains = ['@company.com', '@internal.com']  # Configurable
            if any(domain in to_address.lower() for domain in internal_domains):
                risk_level = "low"

            # Check for risky content
            risky_keywords = ['password', 'credit card', 'confidential', 'urgent wire transfer']
            if any(keyword.lower() in body.lower() for keyword in risky_keywords):
                risk_level = "high"

            # Check for external domains
            if not any(domain in to_address.lower() for domain in internal_domains):
                risk_level = "medium"

        elif action_type == ActionType.LINKEDIN_POST:
            # Assess LinkedIn post risk based on content
            content = action_details.get('content', '')
            hashtags = action_details.get('hashtags', [])

            # Low risk for standard professional content
            if any(keyword in content.lower() for keyword in ['industry insights', 'professional', 'networking']):
                risk_level = "low"

            # High risk for potentially controversial topics
            controversial_topics = ['politics', 'controversial', 'sensitive']
            if any(topic in content.lower() for topic in controversial_topics):
                risk_level = "high"

        elif action_type == ActionType.SCHEDULED_TASK:
            # Assess scheduled task risk based on type and frequency
            task_type = action_details.get('task_type', '')
            frequency = action_details.get('frequency', 'once')

            # Generally low risk for standard scheduled tasks
            if task_type in ['report', 'backup', 'sync']:
                risk_level = "low"
            elif frequency == 'frequent':
                risk_level = "medium"

        # Add more risk assessment logic for other action types
        return risk_level

    def is_auto_approvable(self, action_type: ActionType, action_details: Dict[str, Any],
                          risk_level: str = None) -> tuple[bool, str]:
        """
        Determine if an action can be automatically approved based on risk and policy.

        Args:
            action_type: Type of action
            action_details: Details about the action
            risk_level: Pre-assessed risk level (optional)

        Returns:
            Tuple of (can_auto_approve: bool, reason: str)
        """
        if risk_level is None:
            risk_level = self.assess_risk_level(action_type, action_details)

        # Auto-approve low-risk actions based on type and context
        if risk_level == "low":
            if action_type == ActionType.EMAIL_SEND:
                # Auto-approve internal emails with standard content
                to_address = action_details.get('to', '')
                subject = action_details.get('subject', '')

                if "@company.com" in to_address.lower() and \
                   not any(word in subject.lower() for word in ['urgent', 'confidential']):
                    return True, "Low-risk internal email"

            elif action_type == ActionType.SCHEDULED_TASK:
                # Auto-approve routine maintenance tasks
                task_type = action_details.get('task_type', '')
                if task_type in ['report', 'cleanup', 'backup']:
                    return True, "Low-risk routine task"

        # Check for whitelisted senders/recipients
        if action_type == ActionType.EMAIL_SEND:
            whitelist = ['newsletter@trusted.com', 'updates@service.com']  # Configurable
            to_address = action_details.get('to', '')
            if to_address.lower() in [addr.lower() for addr in whitelist]:
                return True, "Whitelisted recipient"

        return False, f"Requires manual approval for {risk_level} risk action"

    def request_approval_with_auto_evaluation(self,
                                           action_type: ActionType,
                                           action_details: Dict[str, Any],
                                           requested_by: str = "AI_Assistant",
                                           priority: int = 1,
                                           expiration_hours: int = 24,
                                           tags: List[str] = None,
                                           notify_approvers: bool = True) -> str:
        """
        Request approval with automatic evaluation for auto-approvable actions.

        Args:
            action_type: Type of action requiring approval
            action_details: Details about the action
            requested_by: Entity requesting the approval
            priority: Priority of the request (1-5)
            expiration_hours: Hours until request expires
            tags: Tags for categorizing the request
            notify_approvers: Whether to notify approvers

        Returns:
            Approval request ID
        """
        # Assess risk and check if auto-approvable
        risk_level = self.assess_risk_level(action_type, action_details)
        can_auto_approve, auto_reason = self.is_auto_approvable(action_type, action_details, risk_level)

        if can_auto_approve:
            # Automatically approve low-risk actions
            approval_request = ApprovalRequest(
                action_type=action_type,
                action_details=action_details,
                requested_by=requested_by,
                priority=priority,
                expiration_hours=expiration_hours,
                tags=tags or []
            )

            # Auto-approve the request
            approval_request.status = ApprovalStatus.APPROVED
            approval_request.approved_by = "Auto-Approval System"
            approval_request.approved_at = datetime.now()
            approval_request.auto_approved_reason = auto_reason

            # Add to completed approvals
            self.completed_approvals[approval_request.id] = approval_request

            # Save to vault
            self._save_approval_request(approval_request)

            # Execute the action immediately
            self._execute_approved_action(approval_request)

            return approval_request.id
        else:
            # Proceed with normal approval request
            return self.request_approval(
                action_type=action_type,
                action_details=action_details,
                requested_by=requested_by,
                priority=priority,
                expiration_hours=expiration_hours,
                tags=tags,
                notify_approvers=notify_approvers
            )

    def get_auto_approval_rules(self) -> Dict[str, Any]:
        """
        Get current auto-approval rules and configuration.

        Returns:
            Dictionary with auto-approval rules
        """
        return {
            "enabled": True,
            "risk_threshold_for_auto_approval": "low",
            "whitelisted_recipients": ["newsletter@trusted.com", "updates@service.com"],
            "auto_approvable_actions": {
                "emails": {
                    "internal_domains": ["@company.com", "@internal.com"],
                    "allowed_subject_keywords": ["report", "update", "notification"],
                    "disallowed_subject_keywords": ["urgent", "confidential", "wire transfer"]
                },
                "scheduled_tasks": {
                    "routine_types": ["report", "cleanup", "backup", "sync"]
                }
            }
        }

    def update_auto_approval_policy(self, new_policy: Dict[str, Any]):
        """
        Update the auto-approval policy.

        Args:
            new_policy: New policy configuration
        """
        # This would update the internal policy configuration
        # For now, we'll just acknowledge the update
        print(f"Auto-approval policy updated with: {new_policy}")

    def setup_deadline_and_escalation(self, default_timeout_hours: int = 24,
                                    escalation_levels: List[Dict[str, Any]] = None):
        """
        Set up deadlines and escalation mechanisms for approval requests.

        Args:
            default_timeout_hours: Default number of hours before escalation
            escalation_levels: List of escalation configurations
        """
        self.default_timeout_hours = default_timeout_hours
        self.escalation_levels = escalation_levels or [
            {
                "level": 1,
                "after_hours": 4,
                "notify": ["supervisor@company.com"],
                "message": "Approval request is pending for more than 4 hours"
            },
            {
                "level": 2,
                "after_hours": 12,
                "notify": ["manager@company.com", "director@company.com"],
                "message": "Urgent: Approval request pending for more than 12 hours"
            },
            {
                "level": 3,
                "after_hours": 24,
                "notify": ["cfo@company.com", "ceo@company.com"],
                "message": "Critical: Approval request pending for more than 24 hours, taking auto-decline action"
            }
        ]

    def check_for_escalations(self) -> List[Dict[str, Any]]:
        """
        Check for approval requests that need escalation.

        Returns:
            List of escalation actions needed
        """
        now = datetime.now()
        escalations_needed = []

        for request_id, request in self.pending_approvals.items():
            time_elapsed = (now - request.requested_at).total_seconds() / 3600  # Convert to hours

            for level_config in self.escalation_levels:
                if time_elapsed >= level_config["after_hours"] and not request.escalated_to_level.get(level_config["level"], False):
                    escalation_action = {
                        "request_id": request_id,
                        "request": request,
                        "level": level_config["level"],
                        "message": level_config["message"],
                        "notify": level_config["notify"],
                        "time_elapsed": time_elapsed
                    }
                    escalations_needed.append(escalation_action)

                    # Mark that this level has been escalated for this request
                    if not hasattr(request, 'escalated_to_level'):
                        request.escalated_to_level = {}
                    request.escalated_to_level[level_config["level"]] = True

        return escalations_needed

    def process_escalations(self):
        """
        Process any needed escalations by notifying appropriate parties.
        """
        escalations = self.check_for_escalations()

        for escalation in escalations:
            self._handle_escalation(escalation)

    def _handle_escalation(self, escalation: Dict[str, Any]):
        """
        Handle a single escalation by notifying the appropriate parties.

        Args:
            escalation: Escalation information
        """
        request = escalation["request"]

        # Create an escalation notification
        escalation_notification = {
            "request_id": escalation["request_id"],
            "action_type": request.action_type.value,
            "escalation_level": escalation["level"],
            "message": escalation["message"],
            "time_elapsed_hours": escalation["time_elapsed"],
            "requested_by": request.requested_by,
            "original_request_time": request.requested_at.isoformat(),
            "timestamp": datetime.now().isoformat()
        }

        # Save escalation to vault
        item = Item(
            content=json.dumps(escalation_notification, indent=2),
            title=f"Escalation Notice: Level {escalation['level']} for {request.action_type.value}",
            source="enhanced_approval_workflow",
            category=CategoryType.BUSINESS
        )
        item.tags.extend(["approval", "escalation", f"level-{escalation['level']}"])

        self.vault_manager.save_item(item, "escalations")

        # In a real implementation, we would send notifications to the specified parties
        # For now, we'll just log the escalation
        print(f"ESCALATION LEVEL {escalation['level']}: {escalation['message']}")
        print(f"Notifying: {escalation['notify']}")
        print(f"Request ID: {escalation['request_id']}")
        print(f"Time elapsed: {escalation['time_elapsed']:.2f} hours")

        # Handle level 3 escalation (auto-decline after 24 hours if configured)
        if escalation["level"] == 3:
            self._handle_max_timeout_escalation(escalation)

    def _handle_max_timeout_escalation(self, escalation: Dict[str, Any]):
        """
        Handle the maximum timeout escalation, which may auto-decline the request.

        Args:
            escalation: Escalation information
        """
        # Option 1: Auto-decline after maximum timeout
        auto_decline_enabled = True  # This could be configured

        if auto_decline_enabled:
            request_id = escalation["request_id"]

            # Decline the request automatically
            success = self.reject_request(
                request_id,
                rejection_reason="Auto-declined due to timeout - no approval received within 24 hours",
                rejected_by="Escalation System"
            )

            if success:
                print(f"Request {request_id} auto-declined due to timeout.")

                # Log the auto-decline action
                timeout_log = {
                    "request_id": request_id,
                    "action": "auto_decline",
                    "reason": "Timeout",
                    "timestamp": datetime.now().isoformat()
                }

                # Save timeout log to vault
                item = Item(
                    content=json.dumps(timeout_log, indent=2),
                    title=f"Auto-decline Log: {request_id}",
                    source="enhanced_approval_workflow",
                    category=CategoryType.BUSINESS
                )
                item.tags.append("timeout-auto-decline")

                self.vault_manager.save_item(item, "timeout_logs")

    def set_custom_deadline(self, request_id: str, hours_until_deadline: int) -> bool:
        """
        Set a custom deadline for a specific approval request.

        Args:
            request_id: ID of the request
            hours_until_deadline: Number of hours until deadline

        Returns:
            True if successful, False otherwise
        """
        if request_id in self.pending_approvals:
            request = self.pending_approvals[request_id]
            request.expires_at = request.requested_at + timedelta(hours=hours_until_deadline)
            # Save updated request
            self._save_approval_request(request)
            return True
        return False

    def get_approaching_deadlines(self, within_hours: int = 2) -> List[ApprovalRequest]:
        """
        Get approval requests that are approaching their deadline.

        Args:
            within_hours: Deadline window to check

        Returns:
            List of requests approaching deadline
        """
        now = datetime.now()
        deadline_window = timedelta(hours=within_hours)
        approaching_deadlines = []

        for request in self.pending_approvals.values():
            time_to_deadline = request.expires_at - now
            if timedelta(0) < time_to_deadline < deadline_window:
                approaching_deadlines.append(request)

        return approaching_deadlines

    def extend_deadline(self, request_id: str, additional_hours: int) -> bool:
        """
        Extend the deadline for a specific approval request.

        Args:
            request_id: ID of the request
            additional_hours: Number of additional hours

        Returns:
            True if successful, False otherwise
        """
        if request_id in self.pending_approvals:
            request = self.pending_approvals[request_id]
            request.expires_at = request.expires_at + timedelta(hours=additional_hours)

            # Save updated request
            self._save_approval_request(request)
            return True
        return False

    def get_escalation_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about escalations.

        Returns:
            Dictionary with escalation statistics
        """
        # Look for escalation records in the vault
        escalation_dir = Path(self.vault_manager.vault_path) / "escalations"
        timeout_dir = Path(self.vault_manager.vault_path) / "timeout_logs"

        escalation_count = 0
        timeout_count = 0
        level_counts = {}

        if escalation_dir.exists():
            for file_path in escalation_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        escalation_data = json.loads(content)

                        escalation_count += 1

                        level = escalation_data.get("escalation_level", "unknown")
                        level_counts[level] = level_counts.get(level, 0) + 1

                except Exception:
                    continue  # Skip invalid files

        if timeout_dir.exists():
            timeout_count = len(list(timeout_dir.glob("*.json")))

        return {
            "total_escalations": escalation_count,
            "timeout_auto_declarations": timeout_count,
            "escalations_by_level": level_counts,
            "pending_requests_approaching_deadline": len(self.get_approaching_deadlines(within_hours=2))
        }


# Example usage
if __name__ == "__main__":
    print("Enhanced Approval Workflow Example")
    print("=" * 40)

    # Example usage would go here, but we need a vault manager
    print("""
# Example usage:
vault = VaultManager(Path("./vault"))  # Real instantiation
workflow = EnhancedApprovalWorkflow(vault)

# Request approval for sending an email (will be auto-approved if low-risk)
request_id = workflow.request_approval_with_auto_evaluation(
    action_type=ActionType.EMAIL_SEND,
    action_details={
        "to": "team@company.com",
        "subject": "Weekly report update",
        "body": "Here is the weekly report..."
    },
    requested_by="AI_Assistant",
    priority=2,
    tags=["email", "report"]
)

print(f"Approval requested with ID: {request_id}")

# Check if it was auto-approved
request = workflow.get_request_by_id(request_id)
if request.status == ApprovalStatus.APPROVED and hasattr(request, 'auto_approved_reason'):
    print(f"Request auto-approved: {request.auto_approved_reason}")

# Get statistics
stats = workflow.get_approval_statistics()
print(f"Approval rate: {stats['approval_rate']:.2%}")
print(f"Auto-approval rules: {workflow.get_auto_approval_rules()}")
""")