"""
Approval workflow extension for LinkedIn post submissions for the Silver-tier Functional AI Assistant
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import uuid
import json
from pathlib import Path

from ..models import Item, CategoryType
from ..vault_manager import VaultManager
from ..skills.content_drafter import ContentDrafter


class LinkedInApprovalRequest:
    """Represents an approval request for a LinkedIn post."""

    def __init__(self,
                 content: str,
                 title: str = None,
                 post_type: str = "text",
                 visibility: str = "PUBLIC",
                 requested_by: str = "AI_Assistant"):
        self.id = str(uuid.uuid4())
        self.content = content
        self.title = title
        self.post_type = post_type
        self.visibility = visibility
        self.requested_by = requested_by
        self.timestamp = datetime.now()
        self.status = "pending"  # pending, approved, rejected
        self.approved_by = None
        self.approval_timestamp = None
        self.rejection_reason = None


class LinkedInApprovalWorkflow:
    """
    Extends approval workflow specifically for LinkedIn post submissions.
    Integrates with the vault system to manage approval requests.
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault_manager = vault_manager
        self.content_drafter = ContentDrafter(vault_manager)

    def create_approval_request(self,
                               content: str,
                               title: str = None,
                               post_type: str = "text",
                               visibility: str = "PUBLIC",
                               requested_by: str = "AI_Assistant") -> LinkedInApprovalRequest:
        """
        Create an approval request for a LinkedIn post.

        Args:
            content: Content of the post
            title: Title of the post (for articles)
            post_type: Type of post ('text', 'article', etc.)
            visibility: Visibility setting ('PUBLIC', 'CONNECTIONS_ONLY', etc.)
            requested_by: Entity requesting the approval

        Returns:
            LinkedInApprovalRequest object
        """
        approval_request = LinkedInApprovalRequest(
            content=content,
            title=title,
            post_type=post_type,
            visibility=visibility,
            requested_by=requested_by
        )

        # Save the approval request to the vault in the 'approvals' directory
        self._save_approval_request(approval_request)

        return approval_request

    def _save_approval_request(self, approval_request: LinkedInApprovalRequest):
        """Save an approval request to the vault."""
        # Create an item for the approval request
        item = Item(
            content=self._serialize_approval_request(approval_request),
            title=f"LinkedIn Post Approval: {approval_request.title or 'Untitled'}",
            source="linkedin_approval_workflow",
            category=CategoryType.BUSINESS
        )
        item.tags.extend(["linkedin", "approval", "external-post"])

        # Save to the approvals directory in the vault
        self.vault_manager.save_item(item, "approvals")

    def _serialize_approval_request(self, approval_request: LinkedInApprovalRequest) -> str:
        """Serialize an approval request to a string format."""
        data = {
            "id": approval_request.id,
            "content": approval_request.content,
            "title": approval_request.title,
            "post_type": approval_request.post_type,
            "visibility": approval_request.visibility,
            "requested_by": approval_request.requested_by,
            "timestamp": approval_request.timestamp.isoformat(),
            "status": approval_request.status
        }
        return json.dumps(data, indent=2)

    def get_pending_approval_requests(self) -> List[LinkedInApprovalRequest]:
        """
        Get all pending approval requests from the vault.

        Returns:
            List of pending LinkedInApprovalRequest objects
        """
        pending_requests = []

        # Look for approval items in the approvals directory
        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        approval_request = self._deserialize_approval_request(content)

                        # Only include pending requests
                        if approval_request.status == "pending":
                            pending_requests.append(approval_request)
                except Exception:
                    continue  # Skip invalid files

        return pending_requests

    def _deserialize_approval_request(self, content: str) -> LinkedInApprovalRequest:
        """Deserialize a string representation to a LinkedInApprovalRequest object."""
        try:
            data = json.loads(content)
            approval_request = LinkedInApprovalRequest(
                content=data["content"],
                title=data.get("title"),
                post_type=data.get("post_type", "text"),
                visibility=data.get("visibility", "PUBLIC"),
                requested_by=data.get("requested_by", "AI_Assistant")
            )

            # Restore other attributes
            approval_request.id = data["id"]
            approval_request.timestamp = datetime.fromisoformat(data["timestamp"])
            approval_request.status = data.get("status", "pending")
            approval_request.approved_by = data.get("approved_by")
            if data.get("approval_timestamp"):
                approval_request.approval_timestamp = datetime.fromisoformat(data["approval_timestamp"])
            approval_request.rejection_reason = data.get("rejection_reason")

            return approval_request
        except Exception as e:
            raise ValueError(f"Could not deserialize approval request: {str(e)}")

    def approve_request(self, request_id: str, approved_by: str = "human_user") -> bool:
        """
        Approve an approval request.

        Args:
            request_id: ID of the request to approve
            approved_by: Who approved the request

        Returns:
            True if successful, False otherwise
        """
        request = self._find_request_by_id(request_id)
        if not request or request.status != "pending":
            return False

        # Update the request status
        request.status = "approved"
        request.approved_by = approved_by
        request.approval_timestamp = datetime.now()

        # Update the request in the vault
        self._update_approval_request(request)

        return True

    def reject_request(self, request_id: str, rejection_reason: str = "") -> bool:
        """
        Reject an approval request.

        Args:
            request_id: ID of the request to reject
            rejection_reason: Reason for rejection

        Returns:
            True if successful, False otherwise
        """
        request = self._find_request_by_id(request_id)
        if not request or request.status != "pending":
            return False

        # Update the request status
        request.status = "rejected"
        request.rejection_reason = rejection_reason

        # Update the request in the vault
        self._update_approval_request(request)

        return True

    def _find_request_by_id(self, request_id: str) -> Optional[LinkedInApprovalRequest]:
        """Find an approval request by its ID."""
        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        request = self._deserialize_approval_request(content)
                        if request.id == request_id:
                            return request
                except Exception:
                    continue  # Skip invalid files

        return None

    def _update_approval_request(self, approval_request: LinkedInApprovalRequest):
        """Update an existing approval request in the vault."""
        # For simplicity, we'll recreate the file with updated content
        # In a real implementation, you might want to update the specific file

        # Remove the old file
        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob(f"*{approval_request.id}*.json"):
                file_path.unlink()  # Remove the old file

        # Save the updated request
        self._save_approval_request(approval_request)

    def validate_content_before_approval(self, content: str) -> Dict[str, Any]:
        """
        Validate content before creating an approval request.

        Args:
            content: Content to validate

        Returns:
            Dictionary with validation results
        """
        validation_results = {
            "is_valid": True,
            "issues": [],
            "suggestions": [],
            "quality_score": 0.0
        }

        # Check content length
        if len(content) > 2500:
            validation_results["is_valid"] = False
            validation_results["issues"].append("Content exceeds LinkedIn's character limit (2500 characters)")
        elif len(content) < 20:
            validation_results["suggestions"].append("Content is quite short; consider adding more value")

        # Check for spam indicators
        spam_indicators = ["buy now", "click here", "limited time", "act fast", "free money"]
        for indicator in spam_indicators:
            if indicator.lower() in content.lower():
                validation_results["is_valid"] = False
                validation_results["issues"].append(f"Content contains spam indicator: '{indicator}'")

        # Check for engagement elements
        engagement_elements = ["?", "you", "your", "thoughts", "comment", "feedback"]
        has_engagement = any(elem.lower() in content.lower() for elem in engagement_elements)
        if not has_engagement:
            validation_results["suggestions"].append("Consider adding engagement elements to encourage interaction")

        # Use the content drafter's quality rating
        quality_ratings = self.content_drafter.rate_content_quality(content)
        validation_results["quality_score"] = quality_ratings.get("overall", 0.0)

        if quality_ratings.get("engagement_potential", 0) < 0.3:
            validation_results["suggestions"].append("Content has low engagement potential; consider adding questions or calls to action")

        if quality_ratings.get("professionalism", 0) < 0.5:
            validation_results["suggestions"].append("Content professionalism could be improved")

        return validation_results

    def get_approval_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about approval requests.

        Returns:
            Dictionary with approval statistics
        """
        all_requests = []

        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        request = self._deserialize_approval_request(content)
                        all_requests.append(request)
                except Exception:
                    continue  # Skip invalid files

        stats = {
            "total_requests": len(all_requests),
            "pending_requests": len([r for r in all_requests if r.status == "pending"]),
            "approved_requests": len([r for r in all_requests if r.status == "approved"]),
            "rejected_requests": len([r for r in all_requests if r.status == "rejected"]),
            "approval_rate": 0,
            "average_processing_time": 0
        }

        if stats["total_requests"] > 0:
            stats["approval_rate"] = stats["approved_requests"] / stats["total_requests"]

        # Calculate average processing time for approved/rejected requests
        processing_times = []
        for request in all_requests:
            if request.status in ["approved", "rejected"] and request.timestamp and request.approval_timestamp:
                time_diff = request.approval_timestamp - request.timestamp
                processing_times.append(time_diff.total_seconds())

        if processing_times:
            stats["average_processing_time"] = sum(processing_times) / len(processing_times)

        return stats

    def track_approval_status(self, request_id: str) -> Dict[str, Any]:
        """
        Track the status of a specific approval request.

        Args:
            request_id: ID of the request to track

        Returns:
            Dictionary with detailed status information
        """
        request = self._find_request_by_id(request_id)
        if not request:
            return {
                "request_id": request_id,
                "found": False,
                "status": "not_found",
                "message": "Request not found"
            }

        # Calculate time since request was made
        time_since_request = datetime.now() - request.timestamp
        status_info = {
            "request_id": request.id,
            "found": True,
            "status": request.status,
            "title": request.title,
            "requested_by": request.requested_by,
            "timestamp": request.timestamp.isoformat(),
            "time_since_request": time_since_request.total_seconds(),
            "content_preview": request.content[:100] + "..." if len(request.content) > 100 else request.content
        }

        if request.status in ["approved", "rejected"]:
            status_info["approved_by"] = request.approved_by
            status_info["approval_timestamp"] = request.approval_timestamp.isoformat() if request.approval_timestamp else None

        if request.status == "rejected":
            status_info["rejection_reason"] = request.rejection_reason

        return status_info

    def get_recent_activity(self, hours: int = 24) -> List[Dict[str, Any]]:
        """
        Get recent approval activity within a specified time period.

        Args:
            hours: Number of hours to look back

        Returns:
            List of recent activities
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_activities = []

        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        request = self._deserialize_approval_request(content)

                        # Include if the request was created or updated within the time frame
                        if (request.timestamp >= cutoff_time or
                            (request.approval_timestamp and request.approval_timestamp >= cutoff_time)):

                            activity = {
                                "request_id": request.id,
                                "title": request.title,
                                "status": request.status,
                                "requested_by": request.requested_by,
                                "timestamp": request.timestamp.isoformat(),
                                "action": "created"
                            }

                            if request.status in ["approved", "rejected"]:
                                activity["approved_by"] = request.approved_by
                                activity["action_timestamp"] = request.approval_timestamp.isoformat() if request.approval_timestamp else None
                                activity["action"] = "approved" if request.status == "approved" else "rejected"

                            recent_activities.append(activity)
                except Exception:
                    continue  # Skip invalid files

        # Sort by timestamp (most recent first)
        recent_activities.sort(key=lambda x: x.get('action_timestamp', x['timestamp']), reverse=True)

        return recent_activities

    def notify_approval_status(self, request_id: str, notification_method: str = "console") -> bool:
        """
        Send a notification about the approval status.

        Args:
            request_id: ID of the request
            notification_method: Method to send notification ('console', 'file', etc.)

        Returns:
            True if notification was sent successfully
        """
        status_info = self.track_approval_status(request_id)

        if not status_info["found"]:
            return False

        message = f"LinkedIn Post Approval Status Update:\n"
        message += f"Request ID: {status_info['request_id']}\n"
        message += f"Title: {status_info['title']}\n"
        message += f"Status: {status_info['status'].upper()}\n"
        message += f"Requested by: {status_info['requested_by']}\n"

        if status_info['status'] in ['approved', 'rejected']:
            message += f"Approved by: {status_info.get('approved_by', 'N/A')}\n"
            if status_info['status'] == 'rejected':
                message += f"Rejection reason: {status_info.get('rejection_reason', 'N/A')}\n"

        if notification_method == "console":
            print(message)
            return True
        elif notification_method == "file":
            # Write notification to a log file
            notifications_dir = Path(self.vault_manager.vault_path) / "notifications"
            notifications_dir.mkdir(exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = notifications_dir / f"approval_notification_{request_id}_{timestamp}.txt"

            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(message)

            return True
        else:
            # Future implementation could include email, Slack, etc.
            print(f"Notification method '{notification_method}' not implemented yet")
            return False

    def monitor_pending_requests(self, max_age_hours: int = 24) -> List[Dict[str, Any]]:
        """
        Monitor pending requests that are older than a specified age.

        Args:
            max_age_hours: Maximum age in hours for pending requests

        Returns:
            List of pending requests that exceed the age threshold
        """
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        aged_pending_requests = []

        approval_dir = Path(self.vault_manager.vault_path) / "approvals"
        if approval_dir.exists():
            for file_path in approval_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        request = self._deserialize_approval_request(content)

                        # Check if request is pending and older than the cutoff
                        if request.status == "pending" and request.timestamp < cutoff_time:
                            aged_request = {
                                "request_id": request.id,
                                "title": request.title,
                                "requested_by": request.requested_by,
                                "timestamp": request.timestamp.isoformat(),
                                "age_hours": (datetime.now() - request.timestamp).total_seconds() / 3600,
                                "content_preview": request.content[:100] + "..." if len(request.content) > 100 else request.content
                            }
                            aged_pending_requests.append(aged_request)
                except Exception:
                    continue  # Skip invalid files

        return aged_pending_requests

    def get_approval_timeline(self, request_id: str) -> List[Dict[str, Any]]:
        """
        Get a timeline of events for a specific approval request.

        Args:
            request_id: ID of the request

        Returns:
            Timeline of events for the request
        """
        request = self._find_request_by_id(request_id)
        if not request:
            return []

        timeline = []

        # Add initial request event
        timeline.append({
            "timestamp": request.timestamp.isoformat(),
            "event": "Request Created",
            "details": f"LinkedIn post approval requested by {request.requested_by}",
            "status": "created"
        })

        # Add approval/rejection event if applicable
        if request.status in ["approved", "rejected"]:
            timeline.append({
                "timestamp": request.approval_timestamp.isoformat() if request.approval_timestamp else "",
                "event": f"Request {request.status.capitalize()}",
                "details": f"Decision made by {request.approved_by}" if request.approved_by else "Status changed",
                "status": request.status
            })

        # Sort by timestamp
        timeline.sort(key=lambda x: x['timestamp'])

        return timeline

    def handle_rejection(self, request_id: str, modification_suggestions: List[str] = None) -> Dict[str, Any]:
        """
        Handle a rejected approval request and provide modification suggestions.

        Args:
            request_id: ID of the rejected request
            modification_suggestions: Specific suggestions for content modification

        Returns:
            Dictionary with rejection handling results
        """
        request = self._find_request_by_id(request_id)
        if not request or request.status != "rejected":
            return {
                "success": False,
                "message": "Request not found or not rejected",
                "request_id": request_id
            }

        result = {
            "success": True,
            "request_id": request_id,
            "original_content": request.content,
            "rejection_reason": request.rejection_reason,
            "modification_suggestions": [],
            "modified_content": request.content
        }

        # Generate modification suggestions if not provided
        if not modification_suggestions:
            modification_suggestions = self._generate_modification_suggestions(request)

        result["modification_suggestions"] = modification_suggestions

        # Apply suggestions to create modified content
        result["modified_content"] = self._apply_modifications(
            request.content,
            modification_suggestions
        )

        return result

    def _generate_modification_suggestions(self, request: LinkedInApprovalRequest) -> List[str]:
        """
        Generate modification suggestions based on rejection reason and content analysis.

        Args:
            request: The rejected approval request

        Returns:
            List of modification suggestions
        """
        suggestions = []

        # Add suggestions based on rejection reason
        if request.rejection_reason:
            if "spam" in request.rejection_reason.lower():
                suggestions.append("Remove spam-like language and marketing terms")
            if "engagement" in request.rejection_reason.lower():
                suggestions.append("Add more engaging elements like questions or calls to action")
            if "length" in request.rejection_reason.lower():
                suggestions.append("Adjust content length to meet requirements")

        # Analyze content quality and add suggestions
        quality_analysis = self.content_drafter.suggest_improvements(request.content)
        suggestions.extend(quality_analysis)

        # If no specific suggestions were generated, add general ones
        if not suggestions:
            suggestions.append("Consider adding more specific examples or data points")
            suggestions.append("Review the content for clarity and professional tone")
            suggestions.append("Ensure the post aligns with LinkedIn best practices")

        return suggestions

    def _apply_modifications(self, original_content: str, suggestions: List[str]) -> str:
        """
        Apply modification suggestions to content (simplified implementation).

        Args:
            original_content: Original content
            suggestions: List of modification suggestions

        Returns:
            Modified content
        """
        modified_content = original_content

        # Apply modifications based on suggestions
        for suggestion in suggestions:
            # This is a simplified implementation - in a real system,
            # you'd have more sophisticated content modification logic
            if "add more hashtags" in suggestion.lower():
                # Add hashtags if they're missing
                if "#" not in modified_content:
                    modified_content += "\n\n#AI #Business #Innovation"
            elif "add call-to-action" in suggestion.lower():
                # Add a call to action if missing
                if "thoughts" not in modified_content.lower() and "comment" not in modified_content.lower():
                    modified_content += "\n\nWhat are your thoughts on this? Feel free to share your experience."

        return modified_content

    def create_modified_request(self, original_request_id: str, new_content: str,
                              reason_for_modification: str = "") -> Optional[LinkedInApprovalRequest]:
        """
        Create a new approval request based on a modified version of a rejected request.

        Args:
            original_request_id: ID of the original rejected request
            new_content: Modified content for the new request
            reason_for_modification: Reason why the content was modified

        Returns:
            New LinkedInApprovalRequest object or None if failed
        """
        original_request = self._find_request_by_id(original_request_id)
        if not original_request:
            return None

        # Create a new request with the modified content
        new_request = LinkedInApprovalRequest(
            content=new_content,
            title=original_request.title + " (Modified)",
            post_type=original_request.post_type,
            visibility=original_request.visibility,
            requested_by=original_request.requested_by
        )

        # Add modification metadata
        new_request.metadata = {
            "based_on_original_request": original_request_id,
            "modification_reason": reason_for_modification,
            "modification_timestamp": datetime.now().isoformat()
        }

        # Save the new approval request to the vault
        self._save_approval_request(new_request)

        return new_request

    def get_rejection_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about rejected requests and common reasons.

        Returns:
            Dictionary with rejection statistics
        """
        all_requests = []
        rejection_dir = Path(self.vault_manager.vault_path) / "approvals"

        if rejection_dir.exists():
            for file_path in rejection_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        request = self._deserialize_approval_request(content)
                        all_requests.append(request)
                except Exception:
                    continue  # Skip invalid files

        rejected_requests = [r for r in all_requests if r.status == "rejected"]

        # Analyze rejection reasons
        reason_counts = {}
        for request in rejected_requests:
            reason = request.rejection_reason or "No reason provided"
            reason_counts[reason] = reason_counts.get(reason, 0) + 1

        stats = {
            "total_rejected": len(rejected_requests),
            "rejection_rate": len(rejected_requests) / len(all_requests) if all_requests else 0,
            "common_reasons": reason_counts,
            "rejection_trends": self._analyze_rejection_trends(rejected_requests)
        }

        return stats

    def _analyze_rejection_trends(self, rejected_requests: List[LinkedInApprovalRequest]) -> Dict[str, Any]:
        """
        Analyze trends in rejections to identify patterns.

        Args:
            rejected_requests: List of rejected requests

        Returns:
            Dictionary with rejection trend analysis
        """
        # Count by day of week
        day_counts = {}
        for req in rejected_requests:
            day = req.timestamp.strftime("%A")
            day_counts[day] = day_counts.get(day, 0) + 1

        # Count by time of day
        hour_counts = {}
        for req in rejected_requests:
            hour = req.timestamp.hour
            hour_counts[hour] = hour_counts.get(hour, 0) + 1

        # Analyze content characteristics
        content_analysis = {
            "avg_content_length": sum(len(req.content) for req in rejected_requests) / len(rejected_requests) if rejected_requests else 0,
            "hashtags_frequency": sum(1 for req in rejected_requests if '#' in req.content) / len(rejected_requests) if rejected_requests else 0,
            "questions_frequency": sum(1 for req in rejected_requests if '?' in req.content) / len(rejected_requests) if rejected_requests else 0
        }

        return {
            "by_day": day_counts,
            "by_hour": hour_counts,
            "content_analysis": content_analysis
        }

    def process_rejected_content(self, request_id: str, auto_modify: bool = True) -> Dict[str, Any]:
        """
        Process a rejected request through the full rejection workflow.

        Args:
            request_id: ID of the rejected request
            auto_modify: Whether to automatically apply modifications

        Returns:
            Dictionary with processing results
        """
        result = {
            "request_id": request_id,
            "handled": False,
            "modifications_applied": False,
            "new_request_created": False,
            "steps": []
        }

        # Step 1: Verify request is rejected
        request = self._find_request_by_id(request_id)
        if not request or request.status != "rejected":
            result["message"] = "Request not found or not rejected"
            return result

        result["steps"].append("Verified request is rejected")

        # Step 2: Analyze rejection and generate suggestions
        handling_result = self.handle_rejection(request_id)
        result["modification_suggestions"] = handling_result["modification_suggestions"]
        result["steps"].append("Generated modification suggestions")

        # Step 3: Apply modifications if requested
        if auto_modify:
            new_content = self._apply_modifications(
                request.content,
                handling_result["modification_suggestions"]
            )
            result["modifications_applied"] = True
            result["steps"].append("Applied modifications to content")

            # Step 4: Create new request with modified content
            new_request = self.create_modified_request(
                request_id,
                new_content,
                "Content modified based on rejection feedback"
            )

            if new_request:
                result["new_request_created"] = True
                result["new_request_id"] = new_request.id
                result["steps"].append(f"Created new request with ID: {new_request.id}")

        result["handled"] = True
        result["original_content"] = request.content
        result["rejection_reason"] = request.rejection_reason

        return result


# Example usage
if __name__ == "__main__":
    from ..vault_manager import VaultManager
    from pathlib import Path

    # Example of how to use the LinkedIn approval workflow
    print("LinkedIn Approval Workflow Example")
    print("=" * 40)

    # vault = VaultManager(Path("./vault"))  # Real instantiation
    # workflow = LinkedInApprovalWorkflow(vault)

    print("# Example usage:")
    print("""
# Create a workflow instance
# workflow = LinkedInApprovalWorkflow(vault)

# Create content for a LinkedIn post
content = "Just explored how AI is transforming business operations. The key insight is that successful implementation requires both technological capability and organizational readiness."

# Validate the content
validation = workflow.validate_content_before_approval(content)
print(f"Valid: {validation['is_valid']}")
print(f"Issues: {validation['issues']}")

if validation['is_valid']:
    # Create an approval request
    approval_request = workflow.create_approval_request(
        content=content,
        title="AI Transformation Insights",
        post_type="text",
        visibility="PUBLIC"
    )

    print(f"Approval request created with ID: {approval_request.id}")

    # Get pending requests
    pending = workflow.get_pending_approval_requests()
    print(f"Pending requests: {len(pending)}")

    # Approve the request (normally done by a human)
    # workflow.approve_request(approval_request.id, approved_by="user123")
    """)