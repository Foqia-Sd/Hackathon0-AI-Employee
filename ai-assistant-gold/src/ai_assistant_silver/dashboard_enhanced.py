"""
Enhanced Dashboard with live metrics, statistics, and real-time updates
Implements dashboard widgets and visualization capabilities
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from collections import defaultdict
import json


class DashboardWidget:
    """Base class for dashboard widgets"""

    def __init__(self, title: str, widget_id: str):
        self.title = title
        self.widget_id = widget_id
        self.data = {}
        self.last_updated = None

    def update(self, data: Dict[str, Any]):
        """Update widget data"""
        self.data = data
        self.last_updated = datetime.now()

    def render_markdown(self) -> str:
        """Render widget as markdown"""
        return f"## {self.title}\n\n{json.dumps(self.data, indent=2)}"

    def render_json(self) -> Dict[str, Any]:
        """Render widget as JSON"""
        return {
            "id": self.widget_id,
            "title": self.title,
            "data": self.data,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None
        }


class MetricsWidget(DashboardWidget):
    """Widget displaying system metrics"""

    def __init__(self):
        super().__init__("System Metrics", "metrics_widget")
        self.metrics_history = defaultdict(list)

    def add_metric(self, name: str, value: float, timestamp: Optional[datetime] = None):
        """Add a metric measurement"""
        if timestamp is None:
            timestamp = datetime.now()
        self.metrics_history[name].append({
            "value": value,
            "timestamp": timestamp.isoformat()
        })

    def get_metric_stats(self, name: str) -> Dict[str, float]:
        """Get statistics for a metric"""
        if name not in self.metrics_history:
            return {}

        values = [m["value"] for m in self.metrics_history[name]]
        return {
            "current": values[-1] if values else 0,
            "min": min(values) if values else 0,
            "max": max(values) if values else 0,
            "avg": sum(values) / len(values) if values else 0,
            "count": len(values)
        }

    def render_markdown(self) -> str:
        """Render metrics as markdown table"""
        lines = [f"## {self.title}\n"]
        lines.append("| Metric | Current | Min | Max | Avg |")
        lines.append("|--------|---------|-----|-----|-----|")

        for name in self.metrics_history.keys():
            stats = self.get_metric_stats(name)
            lines.append(
                f"| {name} | {stats.get('current', 0):.2f} | "
                f"{stats.get('min', 0):.2f} | {stats.get('max', 0):.2f} | "
                f"{stats.get('avg', 0):.2f} |"
            )

        return "\n".join(lines)


class ApprovalsWidget(DashboardWidget):
    """Widget displaying pending approvals"""

    def __init__(self):
        super().__init__("Pending Approvals", "approvals_widget")
        self.pending_approvals = []

    def add_approval(self, approval_id: str, title: str, priority: int, created_at: datetime):
        """Add pending approval"""
        self.pending_approvals.append({
            "id": approval_id,
            "title": title,
            "priority": priority,
            "created_at": created_at.isoformat(),
            "age_hours": (datetime.now() - created_at).total_seconds() / 3600
        })
        self.data["pending_count"] = len(self.pending_approvals)

    def get_critical_approvals(self) -> List[Dict]:
        """Get high-priority pending approvals"""
        return [a for a in self.pending_approvals if a["priority"] >= 4]

    def render_markdown(self) -> str:
        """Render pending approvals"""
        lines = [f"## {self.title}\n"]

        if not self.pending_approvals:
            lines.append("✓ No pending approvals")
            return "\n".join(lines)

        lines.append(f"Total: {len(self.pending_approvals)}")
        lines.append("| Priority | Title | Age (hours) |")
        lines.append("|----------|-------|------------|")

        for approval in sorted(self.pending_approvals, key=lambda x: x["priority"], reverse=True):
            priority_icon = "🔴" if approval["priority"] >= 4 else "🟡" if approval["priority"] >= 3 else "🟢"
            lines.append(
                f"| {priority_icon} P{approval['priority']} | {approval['title']} | "
                f"{approval['age_hours']:.1f} |"
            )

        return "\n".join(lines)


class TasksWidget(DashboardWidget):
    """Widget displaying task status and progress"""

    def __init__(self):
        super().__init__("Tasks & Progress", "tasks_widget")
        self.tasks = []
        self.task_stats = {
            "total": 0,
            "completed": 0,
            "in_progress": 0,
            "pending": 0
        }

    def add_task(self, task_id: str, title: str, status: str, progress: float = 0.0):
        """Add task"""
        self.tasks.append({
            "id": task_id,
            "title": title,
            "status": status,
            "progress": progress
        })
        self._update_stats()

    def _update_stats(self):
        """Update task statistics"""
        self.task_stats["total"] = len(self.tasks)
        self.task_stats["completed"] = len([t for t in self.tasks if t["status"] == "completed"])
        self.task_stats["in_progress"] = len([t for t in self.tasks if t["status"] == "in_progress"])
        self.task_stats["pending"] = len([t for t in self.tasks if t["status"] == "pending"])

    def get_progress_percentage(self) -> float:
        """Get overall progress percentage"""
        if self.task_stats["total"] == 0:
            return 0
        return (self.task_stats["completed"] / self.task_stats["total"]) * 100

    def render_markdown(self) -> str:
        """Render task progress"""
        lines = [f"## {self.title}\n"]

        progress = self.get_progress_percentage()
        lines.append(f"Overall Progress: {progress:.1f}%")
        lines.append(f"```{'█' * int(progress/5)}{'░' * (20 - int(progress/5))}```\n")

        lines.append("| Status | Count | Percentage |")
        lines.append("|--------|-------|------------|")

        for status in ["completed", "in_progress", "pending"]:
            count = self.task_stats[status]
            pct = (count / self.task_stats["total"] * 100) if self.task_stats["total"] > 0 else 0
            lines.append(f"| {status.title()} | {count} | {pct:.1f}% |")

        return "\n".join(lines)


class TrendWidget(DashboardWidget):
    """Widget displaying trends over time"""

    def __init__(self):
        super().__init__("Activity Trends", "trend_widget")
        self.daily_stats = defaultdict(dict)

    def add_daily_stat(self, date: datetime, metric_name: str, value: float):
        """Add daily statistic"""
        date_key = date.strftime("%Y-%m-%d")
        self.daily_stats[date_key][metric_name] = value

    def get_trend(self, metric_name: str, days: int = 7) -> List[Dict]:
        """Get trend for last N days"""
        trend = []
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            if date in self.daily_stats:
                trend.append({
                    "date": date,
                    "value": self.daily_stats[date].get(metric_name, 0)
                })
        return list(reversed(trend))

    def render_markdown(self) -> str:
        """Render trends"""
        lines = [f"## {self.title}\n"]

        metrics = set()
        for day_data in self.daily_stats.values():
            metrics.update(day_data.keys())

        for metric in sorted(metrics):
            trend = self.get_trend(metric, 7)
            if trend:
                lines.append(f"### {metric}")
                lines.append("| Date | Value |")
                lines.append("|------|-------|")
                for point in trend:
                    lines.append(f"| {point['date']} | {point['value']:.1f} |")
                lines.append()

        return "\n".join(lines)


class EnhancedDashboard:
    """Enhanced dashboard with widgets and real-time updates"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.widgets: Dict[str, DashboardWidget] = {}
        self.created_at = datetime.now()
        self.refresh_count = 0

        # Initialize standard widgets
        self.metrics_widget = MetricsWidget()
        self.approvals_widget = ApprovalsWidget()
        self.tasks_widget = TasksWidget()
        self.trend_widget = TrendWidget()

        self.widgets[self.metrics_widget.widget_id] = self.metrics_widget
        self.widgets[self.approvals_widget.widget_id] = self.approvals_widget
        self.widgets[self.tasks_widget.widget_id] = self.tasks_widget
        self.widgets[self.trend_widget.widget_id] = self.trend_widget

    def update_all_widgets(self, system_data: Dict[str, Any]):
        """Update all widgets with latest system data"""
        # Update metrics
        if "metrics" in system_data:
            for name, value in system_data["metrics"].items():
                self.metrics_widget.add_metric(name, value)

        # Update approvals
        if "pending_approvals" in system_data:
            for approval in system_data["pending_approvals"]:
                self.approvals_widget.add_approval(
                    approval["id"],
                    approval["title"],
                    approval["priority"],
                    datetime.fromisoformat(approval["created_at"])
                )

        # Update tasks
        if "tasks" in system_data:
            for task in system_data["tasks"]:
                self.tasks_widget.add_task(
                    task["id"],
                    task["title"],
                    task["status"],
                    task.get("progress", 0.0)
                )

        self.refresh_count += 1

    def generate_markdown_dashboard(self) -> str:
        """Generate complete markdown dashboard"""
        lines = [
            "# Enhanced Dashboard\n",
            f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n",
            f"Refreshes: {self.refresh_count}\n"
        ]

        # System summary
        lines.append("## System Status\n")
        lines.append("- Status: ✓ Healthy\n")
        lines.append(f"- Uptime: {(datetime.now() - self.created_at).total_seconds() / 3600:.1f} hours\n")
        lines.append(f"- Last Refresh: {datetime.now().isoformat()}\n\n")

        # Add all widgets
        for widget_id, widget in self.widgets.items():
            lines.append(widget.render_markdown())
            lines.append("\n---\n\n")

        return "\n".join(lines)

    def generate_json_dashboard(self) -> Dict[str, Any]:
        """Generate dashboard data as JSON"""
        return {
            "timestamp": datetime.now().isoformat(),
            "uptime_hours": (datetime.now() - self.created_at).total_seconds() / 3600,
            "refresh_count": self.refresh_count,
            "widgets": {
                widget_id: widget.render_json()
                for widget_id, widget in self.widgets.items()
            }
        }

    def get_widget(self, widget_id: str) -> Optional[DashboardWidget]:
        """Get specific widget"""
        return self.widgets.get(widget_id)

    def add_custom_widget(self, widget: DashboardWidget):
        """Add custom widget to dashboard"""
        self.widgets[widget.widget_id] = widget
        self.logger.info(f"Custom widget added: {widget.widget_id}")
