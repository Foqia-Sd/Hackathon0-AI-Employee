"""
Status tracking and reporting utilities for the Silver-tier Functional AI Assistant
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict
import json

from .models import Item, Plan, ApprovalRequest, ItemStatus
from .vault_manager import VaultManager


class StatusReport:
    """
    Represents a status report with metrics and insights.
    """

    def __init__(self):
        self.generated_at = datetime.now()
        self.metrics = {}
        self.trends = {}
        self.alerts = []
        self.summary = ""

    def to_json(self) -> str:
        """Convert the report to JSON format."""
        return json.dumps({
            'generated_at': self.generated_at.isoformat(),
            'metrics': self.metrics,
            'trends': self.trends,
            'alerts': self.alerts,
            'summary': self.summary
        }, indent=2)


class StatusTracker:
    """
    Tracks status of items, plans, and approval requests in the vault.
    Provides reporting and analytics capabilities.
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault_manager = vault_manager

    def generate_status_report(self) -> StatusReport:
        """
        Generate a comprehensive status report.

        Returns:
            StatusReport object with metrics and insights
        """
        report = StatusReport()

        # Collect metrics
        report.metrics = self._collect_metrics()

        # Analyze trends
        report.trends = self._analyze_trends()

        # Identify alerts
        report.alerts = self._identify_alerts()

        # Generate summary
        report.summary = self._generate_summary(report.metrics)

        return report

    def _collect_metrics(self) -> Dict:
        """
        Collect various metrics about the vault state.

        Returns:
            Dictionary of metrics
        """
        # Get item counts by directory
        dir_counts = self.vault_manager.get_item_count_by_directory()

        # Get all items across directories
        all_items = []
        for dir_name in dir_counts.keys():
            all_items.extend(self.vault_manager.list_items(dir_name))

        # Calculate additional metrics
        metrics = {
            'total_items': len(all_items),
            'by_directory': dir_counts,
            'by_status': self._count_by_status(all_items),
            'by_priority': self._count_by_priority(all_items),
            'by_category': self._count_by_category(all_items),
            'avg_processing_time': self._calculate_avg_processing_time(all_items),
            'oldest_item_age': self._calculate_oldest_item_age(all_items),
            'items_needing_attention': self._count_needing_attention(all_items)
        }

        return metrics

    def _count_by_status(self, items: List[Item]) -> Dict[str, int]:
        """Count items by status."""
        counts = defaultdict(int)
        for item in items:
            counts[item.status.value] += 1
        return dict(counts)

    def _count_by_priority(self, items: List[Item]) -> Dict[int, int]:
        """Count items by priority."""
        counts = defaultdict(int)
        for item in items:
            counts[item.priority] += 1
        return dict(counts)

    def _count_by_category(self, items: List[Item]) -> Dict[str, int]:
        """Count items by category."""
        counts = defaultdict(int)
        for item in items:
            category = item.category or "uncategorized"
            counts[category] += 1
        return dict(counts)

    def _calculate_avg_processing_time(self, items: List[Item]) -> float:
        """Calculate average processing time in hours."""
        processing_times = []
        for item in items:
            if item.processed_at and item.created_at:
                time_diff = item.processed_at - item.created_at
                processing_times.append(time_diff.total_seconds() / 3600)  # Convert to hours

        if not processing_times:
            return 0.0

        return sum(processing_times) / len(processing_times)

    def _calculate_oldest_item_age(self, items: List[Item]) -> float:
        """Calculate age of oldest item in days."""
        if not items:
            return 0.0

        oldest = min(item.created_at for item in items)
        age = datetime.now() - oldest
        return age.total_seconds() / (24 * 3600)  # Convert to days

    def _count_needing_attention(self, items: List[Item]) -> int:
        """Count items that need attention (high priority, old, etc.)."""
        count = 0
        for item in items:
            # Items that need attention: high priority (>3) or older than 7 days
            age = (datetime.now() - item.created_at).total_seconds() / (24 * 3600)
            if item.priority > 3 or age > 7:
                count += 1
        return count

    def _analyze_trends(self) -> Dict:
        """
        Analyze trends in the vault data.

        Returns:
            Dictionary of trends
        """
        # Get items from each directory
        inbox_items = self.vault_manager.list_items('inbox')
        needs_action_items = self.vault_manager.list_items('needs_action')
        done_items = self.vault_manager.list_items('done')

        # Calculate trends
        trends = {
            'inbox_growth_rate': self._calculate_growth_rate(inbox_items),
            'completion_rate': self._calculate_completion_rate(done_items, needs_action_items),
            'average_priority': self._calculate_average_priority(inbox_items + needs_action_items),
            'backlog_buildup': self._assess_backlog_buildup(needs_action_items),
            'workflow_efficiency': self._calculate_workflow_efficiency()
        }

        return trends

    def _calculate_growth_rate(self, items: List[Item]) -> float:
        """Calculate growth rate of items."""
        if not items:
            return 0.0

        # Calculate based on creation dates in the last week
        week_ago = datetime.now() - timedelta(days=7)
        recent_items = [item for item in items if item.created_at >= week_ago]

        # Growth rate as percentage increase
        if len(items) == 0:
            return 0.0

        return (len(recent_items) / len(items)) * 100

    def _calculate_completion_rate(self, done_items: List[Item], needs_action_items: List[Item]) -> float:
        """Calculate completion rate."""
        total_processable = len(done_items) + len(needs_action_items)
        if total_processable == 0:
            return 0.0

        return (len(done_items) / total_processable) * 100

    def _calculate_average_priority(self, items: List[Item]) -> float:
        """Calculate average priority of items."""
        if not items:
            return 0.0

        total_priority = sum(item.priority for item in items)
        return total_priority / len(items)

    def _assess_backlog_buildup(self, needs_action_items: List[Item]) -> str:
        """Assess if backlog is building up."""
        if not needs_action_items:
            return "low"

        # Check if items are staying in needs_action for too long
        avg_age = sum((datetime.now() - item.created_at).total_seconds() for item in needs_action_items)
        avg_age /= len(needs_action_items) * 24 * 3600  # Convert to days

        if avg_age > 14:
            return "high"
        elif avg_age > 7:
            return "medium"
        else:
            return "low"

    def _calculate_workflow_efficiency(self) -> Dict[str, float]:
        """Calculate workflow efficiency metrics."""
        # Get items from each directory
        inbox_items = self.vault_manager.list_items('inbox')
        needs_action_items = self.vault_manager.list_items('needs_action')
        done_items = self.vault_manager.list_items('done')

        # Calculate efficiency metrics
        total_processed = len(done_items) + len(needs_action_items)
        total_items = len(inbox_items) + total_processed

        efficiency = {
            'processing_ratio': total_processed / total_items if total_items > 0 else 0,
            'conversion_rate_to_done': len(done_items) / total_processed if total_processed > 0 else 0,
            'average_time_in_needs_action': self._avg_time_in_status(needs_action_items, ItemStatus.NEEDS_ACTION)
        }

        return efficiency

    def _avg_time_in_status(self, items: List[Item], status: ItemStatus) -> float:
        """Calculate average time items spend in a particular status."""
        # For this calculation, we'll estimate based on creation time
        # In a real implementation, we'd track status transitions
        active_items = [item for item in items if item.status == status]

        if not active_items:
            return 0.0

        total_time = 0
        for item in active_items:
            time_in_status = datetime.now() - item.created_at
            total_time += time_in_status.total_seconds()

        return total_time / len(active_items) / 3600  # Convert to hours

    def _identify_alerts(self) -> List[str]:
        """
        Identify potential issues or alerts.

        Returns:
            List of alert messages
        """
        alerts = []

        # Get metrics to evaluate
        metrics = self._collect_metrics()
        trends = self._analyze_trends()

        # Check for high-priority alerts
        if metrics['by_directory']['inbox'] > 50:
            alerts.append("High volume in Inbox (>50 items)")

        if metrics['by_directory']['needs_action'] > 30:
            alerts.append("Large backlog in Needs Action (>30 items)")

        if metrics['items_needing_attention'] > 0:
            alerts.append(f"{metrics['items_needing_attention']} items need immediate attention")

        if trends['backlog_buildup'] == 'high':
            alerts.append("Backlog is building up rapidly")

        if metrics['oldest_item_age'] > 30:
            alerts.append(f"Oldest item is {metrics['oldest_item_age']:.1f} days old")

        # Check for completion rate issues
        if trends['completion_rate'] < 50:
            alerts.append(f"Low completion rate: {trends['completion_rate']:.1f}%")

        # Check for workflow inefficiencies
        if trends['workflow_efficiency']['processing_ratio'] < 0.5:
            alerts.append(f"Low processing ratio: {trends['workflow_efficiency']['processing_ratio']:.1%}")

        if trends['workflow_efficiency']['conversion_rate_to_done'] < 0.3:
            alerts.append(f"Low conversion to done: {trends['workflow_efficiency']['conversion_rate_to_done']:.1%}")

        return alerts

    def _generate_summary(self, metrics: Dict) -> str:
        """
        Generate a textual summary of the status.

        Args:
            metrics: Metrics dictionary

        Returns:
            Summary string
        """
        total_items = metrics['total_items']
        inbox_count = metrics['by_directory'].get('inbox', 0)
        needs_action_count = metrics['by_directory'].get('needs_action', 0)
        done_count = metrics['by_directory'].get('done', 0)

        summary = f"Status Summary: {total_items} total items | "
        summary += f"{inbox_count} in inbox | "
        summary += f"{needs_action_count} needing action | "
        summary += f"{done_count} completed"

        return summary

    def get_items_by_criteria(self,
                            status: ItemStatus = None,
                            priority_min: int = None,
                            priority_max: int = None,
                            days_old: int = None,
                            category: str = None) -> List[Item]:
        """
        Get items matching specific criteria.

        Args:
            status: Filter by status
            priority_min: Minimum priority
            priority_max: Maximum priority
            days_old: Maximum age in days
            category: Filter by category

        Returns:
            List of matching items
        """
        all_items = []
        for dir_name in self.vault_manager.get_item_count_by_directory().keys():
            all_items.extend(self.vault_manager.list_items(dir_name))

        filtered_items = []
        for item in all_items:
            match = True

            if status and item.status != status:
                match = False
            if priority_min and item.priority < priority_min:
                match = False
            if priority_max and item.priority > priority_max:
                match = False
            if days_old:
                age = (datetime.now() - item.created_at).total_seconds() / (24 * 3600)
                if age > days_old:
                    match = False
            if category and item.category != category:
                match = False

            if match:
                filtered_items.append(item)

        return filtered_items

    def get_stale_items(self, days: int = 7) -> List[Item]:
        """
        Get items that haven't been updated in the specified number of days.

        Args:
            days: Number of days to consider as stale

        Returns:
            List of stale items
        """
        all_items = []
        for dir_name in self.vault_manager.get_item_count_by_directory().keys():
            all_items.extend(self.vault_manager.list_items(dir_name))

        stale_threshold = datetime.now() - timedelta(days=days)
        stale_items = [item for item in all_items if item.updated_at < stale_threshold]

        return stale_items

    def track_item_workflow(self, item_id: str) -> List[Dict]:
        """
        Track the workflow history of a specific item.

        Args:
            item_id: ID of the item to track

        Returns:
            List of status transitions for the item
        """
        # In this implementation, we'll simulate workflow tracking by checking
        # which directories the item has been in based on its metadata
        # A full implementation would require a dedicated workflow tracking system

        # For now, return basic information about the item's current state
        for dir_name in self.vault_manager.get_item_count_by_directory().keys():
            item = self.vault_manager.load_item(item_id, dir_name)
            if item:
                return [{
                    'item_id': item.id,
                    'current_status': item.status,
                    'current_directory': dir_name,
                    'created_at': item.created_at,
                    'updated_at': item.updated_at,
                    'processed_at': item.processed_at
                }]

        return []

    def export_report(self, filepath: Path) -> bool:
        """
        Export the status report to a file.

        Args:
            filepath: Path to save the report

        Returns:
            True if successful, False otherwise
        """
        try:
            report = self.generate_status_report()
            filepath.write_text(report.to_json(), encoding='utf-8')
            return True
        except Exception as e:
            print(f"Error exporting report: {str(e)}")
            return False


# Example usage:
if __name__ == "__main__":
    from .vault_manager import VaultManager

    # Create a vault manager instance
    vault = VaultManager(Path("./vault"))

    # Create a status tracker
    tracker = StatusTracker(vault)

    # Generate a status report
    report = tracker.generate_status_report()

    print("Status Report Generated")
    print("=" * 30)
    print(f"Generated at: {report.generated_at}")
    print(f"Summary: {report.summary}")
    print(f"Alerts: {len(report.alerts)}")
    for alert in report.alerts:
        print(f"  - {alert}")

    print(f"\nMetrics: {json.dumps(report.metrics, indent=2)}")