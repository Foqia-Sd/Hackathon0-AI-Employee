"""
Monitoring and alerting for system health
Tracks metrics, detects anomalies, and alerts on issues
"""

import logging
from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field


class AlertLevel(str, Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class MetricType(str, Enum):
    """Types of metrics tracked"""
    COUNTER = "counter"        # Monotonically increasing value
    GAUGE = "gauge"            # Point-in-time measurement
    HISTOGRAM = "histogram"    # Distribution of values
    TIMER = "timer"            # Duration measurement


@dataclass
class Metric:
    """Represents a system metric"""
    name: str
    value: float
    metric_type: MetricType
    timestamp: datetime = field(default_factory=datetime.now)
    tags: Dict[str, str] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"{self.name}={self.value} [{self.metric_type.value}]"


@dataclass
class Alert:
    """Represents a system alert"""
    id: str
    title: str
    level: AlertLevel
    message: str
    timestamp: datetime = field(default_factory=datetime.now)
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def resolve(self):
        """Mark alert as resolved"""
        self.resolved = True
        self.resolved_at = datetime.now()


class HealthStatus(str, Enum):
    """System health status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class SystemMonitor:
    """Monitors system health and performance"""

    def __init__(self, alert_threshold: float = 0.8):
        self.logger = logging.getLogger(__name__)
        self.metrics: Dict[str, List[Metric]] = {}
        self.alerts: List[Alert] = []
        self.alert_threshold = alert_threshold
        self.health_status = HealthStatus.HEALTHY
        self.start_time = datetime.now()
        self.alert_id_counter = 0

    def record_metric(self, name: str, value: float, metric_type: MetricType, tags: Optional[Dict] = None):
        """Record a system metric"""
        metric = Metric(name, value, metric_type, tags=tags or {})
        if name not in self.metrics:
            self.metrics[name] = []
        self.metrics[name].append(metric)
        self._check_metric_threshold(metric)

    def _check_metric_threshold(self, metric: Metric):
        """Check if metric exceeds threshold and raise alert"""
        if metric.value > self.alert_threshold * 100:
            self._create_alert(
                AlertLevel.WARNING,
                f"Metric {metric.name} exceeds threshold",
                f"Value: {metric.value}, Threshold: {self.alert_threshold * 100}"
            )
            self.health_status = HealthStatus.DEGRADED

    def _create_alert(self, level: AlertLevel, title: str, message: str, metadata: Optional[Dict] = None):
        """Create a new alert"""
        self.alert_id_counter += 1
        alert = Alert(
            id=f"alert_{self.alert_id_counter}",
            title=title,
            level=level,
            message=message,
            metadata=metadata or {}
        )
        self.alerts.append(alert)
        self.logger.warning(f"[ALERT] {level.value.upper()}: {title} - {message}")
        return alert

    def get_health_status(self) -> str:
        """Get current system health status"""
        active_alerts = [a for a in self.alerts if not a.resolved and a.level == AlertLevel.CRITICAL]
        if active_alerts:
            self.health_status = HealthStatus.UNHEALTHY
        else:
            degraded_alerts = [a for a in self.alerts if not a.resolved and a.level == AlertLevel.WARNING]
            if degraded_alerts:
                self.health_status = HealthStatus.DEGRADED
            else:
                self.health_status = HealthStatus.HEALTHY

        return self.health_status.value

    def get_uptime(self) -> Dict[str, Any]:
        """Get system uptime metrics"""
        uptime = datetime.now() - self.start_time
        return {
            "start_time": self.start_time.isoformat(),
            "uptime_seconds": uptime.total_seconds(),
            "uptime_hours": uptime.total_seconds() / 3600,
            "uptime_days": uptime.days
        }

    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of all recorded metrics"""
        summary = {}
        for name, metrics_list in self.metrics.items():
            if metrics_list:
                values = [m.value for m in metrics_list]
                summary[name] = {
                    "latest": values[-1],
                    "min": min(values),
                    "max": max(values),
                    "avg": sum(values) / len(values),
                    "count": len(values)
                }
        return summary

    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get list of active (unresolved) alerts"""
        active = [a for a in self.alerts if not a.resolved]
        return [
            {
                "id": a.id,
                "title": a.title,
                "level": a.level.value,
                "message": a.message,
                "timestamp": a.timestamp.isoformat()
            }
            for a in active
        ]

    def get_system_health_report(self) -> Dict[str, Any]:
        """Get comprehensive system health report"""
        return {
            "timestamp": datetime.now().isoformat(),
            "health_status": self.get_health_status(),
            "uptime": self.get_uptime(),
            "metrics": self.get_metrics_summary(),
            "active_alerts": self.get_active_alerts(),
            "total_alerts": len(self.alerts),
            "resolved_alerts": len([a for a in self.alerts if a.resolved])
        }


class PerformanceMonitor:
    """Monitors performance metrics"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.timers: Dict[str, List[float]] = {}
        self.operations_count: Dict[str, int] = {}

    def start_timer(self, name: str) -> float:
        """Start a performance timer"""
        import time
        return time.time()

    def end_timer(self, name: str, start_time: float):
        """End a performance timer and record duration"""
        import time
        duration = time.time() - start_time
        if name not in self.timers:
            self.timers[name] = []
        self.timers[name].append(duration)
        self.operations_count[name] = self.operations_count.get(name, 0) + 1

    def get_performance_stats(self, name: str) -> Optional[Dict[str, float]]:
        """Get performance statistics for an operation"""
        if name not in self.timers or not self.timers[name]:
            return None

        times = self.timers[name]
        return {
            "operation": name,
            "count": len(times),
            "min_ms": min(times) * 1000,
            "max_ms": max(times) * 1000,
            "avg_ms": (sum(times) / len(times)) * 1000,
            "total_ms": sum(times) * 1000
        }

    def get_all_performance_stats(self) -> Dict[str, Dict[str, float]]:
        """Get performance statistics for all operations"""
        stats = {}
        for name in self.timers.keys():
            perf = self.get_performance_stats(name)
            if perf:
                stats[name] = perf
        return stats

    def report_performance(self):
        """Generate performance report"""
        self.logger.info("=== Performance Report ===")
        for name, stats in self.get_all_performance_stats().items():
            self.logger.info(
                f"{name}: {stats['count']} ops, "
                f"avg={stats['avg_ms']:.2f}ms, "
                f"min={stats['min_ms']:.2f}ms, "
                f"max={stats['max_ms']:.2f}ms"
            )


class ServiceHealthCheck:
    """Periodic health checks for services"""

    def __init__(self, interval_seconds: int = 60):
        self.logger = logging.getLogger(__name__)
        self.interval_seconds = interval_seconds
        self.last_check = None
        self.is_healthy = True

    def check_vault_health(self, vault_path: str) -> bool:
        """Check if vault is accessible and operational"""
        try:
            from pathlib import Path
            vault = Path(vault_path)
            return vault.exists() and vault.is_dir()
        except Exception as error:
            self.logger.error(f"Vault health check failed: {str(error)}")
            return False

    def check_database_health(self) -> bool:
        """Check if database is operational"""
        try:
            # Placeholder for database health check
            return True
        except Exception as error:
            self.logger.error(f"Database health check failed: {str(error)}")
            return False

    def check_api_availability(self, endpoint: str) -> bool:
        """Check if API endpoint is available"""
        try:
            import requests
            response = requests.get(endpoint, timeout=5)
            return response.status_code == 200
        except Exception as error:
            self.logger.warning(f"API health check failed for {endpoint}: {str(error)}")
            return False

    def run_all_checks(self, config: Dict[str, Any]) -> Dict[str, bool]:
        """Run all health checks"""
        checks = {
            "vault": self.check_vault_health(config.get("vault_path", ".")),
            "database": self.check_database_health(),
        }

        # Check APIs if configured
        if "api_endpoints" in config:
            for api_name, endpoint in config["api_endpoints"].items():
                checks[f"api_{api_name}"] = self.check_api_availability(endpoint)

        self.last_check = datetime.now()
        return checks

    def should_check(self) -> bool:
        """Check if enough time has passed for next health check"""
        if not self.last_check:
            return True
        elapsed = (datetime.now() - self.last_check).total_seconds()
        return elapsed >= self.interval_seconds
