"""
Comprehensive error handling and recovery for the Silver-tier Functional AI Assistant
Implements error classification, recovery strategies, and resilience mechanisms
"""

import logging
from enum import Enum
from typing import Optional, Callable, Any, Dict, List
from datetime import datetime, timedelta
import traceback


class ErrorSeverity(str, Enum):
    """Classification of error severity levels"""
    CRITICAL = "critical"      # System must halt
    ERROR = "error"            # Operation failed, user notification needed
    WARNING = "warning"        # Operation partially succeeded
    INFO = "info"              # Informational, no action needed


class ErrorType(str, Enum):
    """Classification of error types"""
    VAULT_OPERATION = "vault_operation"
    EXTERNAL_SERVICE = "external_service"
    DATA_VALIDATION = "data_validation"
    AUTHENTICATION = "authentication"
    CONFIGURATION = "configuration"
    RESOURCE_EXHAUSTED = "resource_exhausted"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


class RecoveryStrategy(str, Enum):
    """Recovery strategies for different error scenarios"""
    RETRY = "retry"                    # Retry the operation
    FALLBACK = "fallback"              # Use alternative approach
    QUEUE = "queue"                    # Queue for later processing
    GRACEFUL_DEGRADE = "graceful_degrade"  # Reduce functionality
    ABORT = "abort"                    # Stop and report error
    SKIP = "skip"                      # Skip this item and continue


class ErrorContext:
    """Encapsulates error information and context"""

    def __init__(
        self,
        error: Exception,
        error_type: ErrorType = ErrorType.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        component: str = "unknown",
        action: str = "unknown",
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.error = error
        self.error_type = error_type
        self.severity = severity
        self.component = component
        self.action = action
        self.metadata = metadata or {}
        self.timestamp = datetime.now()
        self.traceback_str = traceback.format_exc()
        self.retry_count = 0
        self.max_retries = 3
        self.is_recovered = False
        self.recovery_strategy = None

    def __str__(self) -> str:
        return f"[{self.severity.upper()}] {self.component}: {self.action} - {str(self.error)}"

    def to_dict(self) -> Dict[str, Any]:
        """Convert error context to dictionary for logging/storage"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "error_type": self.error_type.value,
            "severity": self.severity.value,
            "component": self.component,
            "action": self.action,
            "error_message": str(self.error),
            "error_class": self.__class__.__name__,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "is_recovered": self.is_recovered,
            "recovery_strategy": self.recovery_strategy.value if self.recovery_strategy else None,
            "metadata": self.metadata
        }


class ErrorRecoveryManager:
    """Manages error recovery strategies and resilience"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.recovery_strategies: Dict[ErrorType, List[RecoveryStrategy]] = {
            ErrorType.EXTERNAL_SERVICE: [RecoveryStrategy.RETRY, RecoveryStrategy.FALLBACK, RecoveryStrategy.GRACEFUL_DEGRADE],
            ErrorType.TIMEOUT: [RecoveryStrategy.RETRY, RecoveryStrategy.QUEUE],
            ErrorType.RESOURCE_EXHAUSTED: [RecoveryStrategy.QUEUE, RecoveryStrategy.GRACEFUL_DEGRADE],
            ErrorType.DATA_VALIDATION: [RecoveryStrategy.SKIP, RecoveryStrategy.FALLBACK],
            ErrorType.VAULT_OPERATION: [RecoveryStrategy.RETRY, RecoveryStrategy.FALLBACK],
        }
        self.error_backoff_seconds = 1
        self.error_backoff_max = 60

    def handle_error(
        self,
        error: Exception,
        error_type: ErrorType = ErrorType.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        component: str = "unknown",
        action: str = "unknown",
        metadata: Optional[Dict[str, Any]] = None,
        recovery_callback: Optional[Callable] = None
    ) -> Optional[Any]:
        """
        Handle an error with automatic recovery attempt

        Args:
            error: The exception that occurred
            error_type: Classification of error type
            severity: Error severity level
            component: Component where error occurred
            action: Action being performed
            metadata: Additional error context
            recovery_callback: Function to call for recovery

        Returns:
            Result of recovery attempt or None
        """
        context = ErrorContext(error, error_type, severity, component, action, metadata)
        self.logger.error(str(context))

        # Determine recovery strategy
        strategy = self._select_recovery_strategy(context)
        context.recovery_strategy = strategy

        # Attempt recovery
        if recovery_callback and strategy == RecoveryStrategy.RETRY:
            return self._retry_recovery(context, recovery_callback)
        elif strategy == RecoveryStrategy.FALLBACK:
            return self._fallback_recovery(context)
        elif strategy == RecoveryStrategy.QUEUE:
            return self._queue_recovery(context)
        elif strategy == RecoveryStrategy.GRACEFUL_DEGRADE:
            return self._graceful_degrade(context)
        elif strategy == RecoveryStrategy.SKIP:
            return self._skip_recovery(context)
        else:
            return self._abort_recovery(context)

    def _select_recovery_strategy(self, context: ErrorContext) -> RecoveryStrategy:
        """Select appropriate recovery strategy based on error type"""
        strategies = self.recovery_strategies.get(context.error_type, [RecoveryStrategy.ABORT])
        if strategies:
            return strategies[0]  # Use first (most preferred) strategy
        return RecoveryStrategy.ABORT

    def _retry_recovery(self, context: ErrorContext, callback: Callable) -> Optional[Any]:
        """Attempt to recover by retrying the operation"""
        while context.retry_count < context.max_retries:
            try:
                context.retry_count += 1
                self.logger.info(f"Retrying operation (attempt {context.retry_count}/{context.max_retries})")
                result = callback()
                context.is_recovered = True
                self.logger.info("Recovery successful via retry")
                return result
            except Exception as retry_error:
                self.logger.warning(f"Retry attempt {context.retry_count} failed: {str(retry_error)}")
                if context.retry_count < context.max_retries:
                    # Wait before next retry
                    import time
                    time.sleep(min(self.error_backoff_seconds ** context.retry_count, self.error_backoff_max))

        self.logger.error("Recovery failed: max retries exceeded")
        return None

    def _fallback_recovery(self, context: ErrorContext) -> Any:
        """Attempt fallback strategy"""
        self.logger.info("Attempting fallback recovery strategy")
        context.is_recovered = True
        return None  # Fallback returns None or default value

    def _queue_recovery(self, context: ErrorContext) -> Any:
        """Queue operation for later retry"""
        self.logger.info("Queuing operation for later processing")
        context.is_recovered = True
        return {"queued": True, "error_context": context.to_dict()}

    def _graceful_degrade(self, context: ErrorContext) -> Any:
        """Degrade functionality gracefully"""
        self.logger.warning("Gracefully degrading functionality due to error")
        context.is_recovered = True
        return {"degraded": True, "status": "partial"}

    def _skip_recovery(self, context: ErrorContext) -> Any:
        """Skip problematic item and continue"""
        self.logger.info("Skipping item due to error")
        context.is_recovered = True
        return {"skipped": True}

    def _abort_recovery(self, context: ErrorContext) -> Any:
        """Abort operation and report error"""
        self.logger.error("Recovery aborted - operation failed")
        context.is_recovered = False
        return {"error": str(context.error), "severity": context.severity.value}


class ExternalServiceCircuitBreaker:
    """Circuit breaker pattern for external services"""

    class State(str, Enum):
        CLOSED = "closed"          # Normal operation
        OPEN = "open"              # Failing, reject requests
        HALF_OPEN = "half_open"    # Testing recovery

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout_seconds: int = 60,
        success_threshold: int = 2
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout_seconds = recovery_timeout_seconds
        self.success_threshold = success_threshold
        self.state = self.State.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.logger = logging.getLogger(__name__)

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        if self.state == self.State.OPEN:
            if self._should_attempt_reset():
                self.state = self.State.HALF_OPEN
                self.success_count = 0
                self.logger.info(f"Circuit breaker {self.name} transitioning to HALF_OPEN")
            else:
                raise Exception(f"Circuit breaker {self.name} is OPEN - service unavailable")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as error:
            self._on_failure()
            raise error

    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0

        if self.state == self.State.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self.state = self.State.CLOSED
                self.logger.info(f"Circuit breaker {self.name} transitioning to CLOSED")

    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        self.success_count = 0

        if self.failure_count >= self.failure_threshold:
            self.state = self.State.OPEN
            self.logger.error(f"Circuit breaker {self.name} transitioning to OPEN")

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt recovery"""
        if not self.last_failure_time:
            return True
        elapsed = (datetime.now() - self.last_failure_time).total_seconds()
        return elapsed >= self.recovery_timeout_seconds

    def get_state(self) -> str:
        """Get current state of circuit breaker"""
        return self.state.value


class VaultBackupManager:
    """Manages backup and recovery for vault data"""

    def __init__(self, vault_path: str, backup_dir: str):
        self.vault_path = vault_path
        self.backup_dir = backup_dir
        self.logger = logging.getLogger(__name__)
        self.max_backups = 10
        self.backup_interval_hours = 24

    def create_backup(self) -> Optional[str]:
        """Create a backup of vault data"""
        try:
            from pathlib import Path
            import shutil
            import time

            backup_path = Path(self.backup_dir) / f"backup_{int(time.time())}"
            backup_path.mkdir(parents=True, exist_ok=True)

            # Copy vault contents
            vault = Path(self.vault_path)
            for item in vault.iterdir():
                if item.is_dir():
                    shutil.copytree(item, backup_path / item.name)
                else:
                    shutil.copy2(item, backup_path)

            self.logger.info(f"Backup created at {backup_path}")
            self._cleanup_old_backups()
            return str(backup_path)
        except Exception as error:
            self.logger.error(f"Backup creation failed: {str(error)}")
            return None

    def restore_backup(self, backup_path: str) -> bool:
        """Restore vault data from a backup"""
        try:
            from pathlib import Path
            import shutil

            vault = Path(self.vault_path)
            backup = Path(backup_path)

            if not backup.exists():
                self.logger.error(f"Backup path does not exist: {backup_path}")
                return False

            # Clear current vault
            for item in vault.iterdir():
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()

            # Restore from backup
            for item in backup.iterdir():
                if item.is_dir():
                    shutil.copytree(item, vault / item.name)
                else:
                    shutil.copy2(item, vault)

            self.logger.info(f"Restored from backup: {backup_path}")
            return True
        except Exception as error:
            self.logger.error(f"Restore failed: {str(error)}")
            return False

    def _cleanup_old_backups(self):
        """Remove old backups exceeding max retention"""
        try:
            from pathlib import Path

            backup_dir = Path(self.backup_dir)
            backups = sorted(backup_dir.iterdir(), key=lambda x: x.stat().st_mtime)

            if len(backups) > self.max_backups:
                for old_backup in backups[:-self.max_backups]:
                    import shutil
                    shutil.rmtree(old_backup)
                    self.logger.info(f"Cleaned up old backup: {old_backup}")
        except Exception as error:
            self.logger.warning(f"Backup cleanup failed: {str(error)}")
