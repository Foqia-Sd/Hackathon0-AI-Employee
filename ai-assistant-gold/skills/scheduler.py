"""
Scheduler skill with cron integration for the Silver-tier Functional AI Assistant
"""

import asyncio
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass
from enum import Enum
import uuid
import json
from pathlib import Path
import croniter
from concurrent.futures import ThreadPoolExecutor
import signal
import sys

from ..models import Item, CategoryType
from ..vault_manager import VaultManager


class TaskStatus(Enum):
    """Status of a scheduled task."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    """Priority of a scheduled task."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class ScheduledTask:
    """Represents a scheduled task."""
    id: str
    name: str
    function: Callable
    args: tuple
    kwargs: dict
    schedule: str  # Cron expression or datetime
    created_at: datetime
    scheduled_time: datetime
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    result: Any = None
    error: Optional[str] = None
    max_retries: int = 3
    retry_count: int = 0
    tags: List[str] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []


class SchedulerError(Exception):
    """Custom exception for scheduler operations."""
    pass


class TaskScheduler:
    """
    Scheduler with cron integration for managing scheduled tasks.
    Supports cron-style scheduling, task persistence, and execution management.
    """

    def __init__(self, vault_manager: VaultManager, max_workers: int = 4):
        self.vault_manager = vault_manager
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.tasks: Dict[str, ScheduledTask] = {}
        self.cron_tasks: Dict[str, ScheduledTask] = {}
        self.running = False
        self.scheduler_thread = None
        self.lock = threading.Lock()

        # Load any persisted tasks
        self._load_persisted_tasks()

    def schedule_task(self,
                     name: str,
                     function: Callable,
                     args: tuple = (),
                     kwargs: dict = None,
                     schedule: str = None,
                     run_once: bool = True,
                     priority: TaskPriority = TaskPriority.MEDIUM,
                     max_retries: int = 3,
                     tags: List[str] = None) -> str:
        """
        Schedule a task to run at a specific time or according to a cron schedule.

        Args:
            name: Name of the task
            function: Function to execute
            args: Arguments to pass to the function
            kwargs: Keyword arguments to pass to the function
            schedule: Cron expression or ISO format datetime string
            run_once: Whether the task should run once or repeatedly (if cron schedule)
            priority: Priority of the task
            max_retries: Maximum number of retries for failed tasks
            tags: Tags for the task

        Returns:
            Task ID
        """
        if kwargs is None:
            kwargs = {}

        task_id = str(uuid.uuid4())

        if run_once:
            # Schedule for a specific time
            if schedule:
                scheduled_time = self._parse_schedule(schedule)
            else:
                scheduled_time = datetime.now()
        else:
            # This is a recurring task based on cron
            scheduled_time = self._get_next_cron_time(schedule)

        task = ScheduledTask(
            id=task_id,
            name=name,
            function=function,
            args=args,
            kwargs=kwargs,
            schedule=schedule,
            created_at=datetime.now(),
            scheduled_time=scheduled_time,
            priority=priority,
            max_retries=max_retries,
            tags=tags or []
        )

        with self.lock:
            self.tasks[task_id] = task

            # If it's a recurring task, add to cron tasks
            if not run_once and schedule:
                self.cron_tasks[task_id] = task

        # Persist the task
        self._persist_task(task)

        return task_id

    def schedule_cron_task(self,
                          name: str,
                          function: Callable,
                          args: tuple = (),
                          kwargs: dict = None,
                          cron_expression: str = None,
                          priority: TaskPriority = TaskPriority.MEDIUM,
                          max_retries: int = 3,
                          tags: List[str] = None) -> str:
        """
        Schedule a task to run according to a cron expression.

        Args:
            name: Name of the task
            function: Function to execute
            args: Arguments to pass to the function
            kwargs: Keyword arguments to pass to the function
            cron_expression: Cron expression for scheduling
            priority: Priority of the task
            max_retries: Maximum number of retries for failed tasks
            tags: Tags for the task

        Returns:
            Task ID
        """
        return self.schedule_task(
            name=name,
            function=function,
            args=args,
            kwargs=kwargs,
            schedule=cron_expression,
            run_once=False,
            priority=priority,
            max_retries=max_retries,
            tags=tags
        )

    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a scheduled task.

        Args:
            task_id: ID of the task to cancel

        Returns:
            True if task was cancelled, False otherwise
        """
        with self.lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                if task.status in [TaskStatus.PENDING, TaskStatus.RUNNING]:
                    task.status = TaskStatus.CANCELLED
                    # Remove from cron tasks if it's there
                    if task_id in self.cron_tasks:
                        del self.cron_tasks[task_id]

                    # Persist the updated task
                    self._persist_task(task)
                    return True
            return False

    def get_task(self, task_id: str) -> Optional[ScheduledTask]:
        """
        Get information about a specific task.

        Args:
            task_id: ID of the task

        Returns:
            ScheduledTask object or None if not found
        """
        with self.lock:
            return self.tasks.get(task_id)

    def get_tasks_by_status(self, status: TaskStatus) -> List[ScheduledTask]:
        """
        Get all tasks with a specific status.

        Args:
            status: Status to filter by

        Returns:
            List of ScheduledTask objects
        """
        with self.lock:
            return [task for task in self.tasks.values() if task.status == status]

    def get_pending_tasks(self) -> List[ScheduledTask]:
        """
        Get all pending tasks.

        Returns:
            List of pending ScheduledTask objects
        """
        return self.get_tasks_by_status(TaskStatus.PENDING)

    def get_running_tasks(self) -> List[ScheduledTask]:
        """
        Get all running tasks.

        Returns:
            List of running ScheduledTask objects
        """
        return self.get_tasks_by_status(TaskStatus.RUNNING)

    def get_completed_tasks(self) -> List[ScheduledTask]:
        """
        Get all completed tasks.

        Returns:
            List of completed ScheduledTask objects
        """
        return self.get_tasks_by_status(TaskStatus.COMPLETED)

    def start(self):
        """Start the scheduler."""
        if not self.running:
            self.running = True
            self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self.scheduler_thread.start()

    def stop(self):
        """Stop the scheduler."""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)  # Wait up to 5 seconds
        self.executor.shutdown(wait=True)

    def _scheduler_loop(self):
        """Main scheduler loop that checks for tasks to execute."""
        while self.running:
            try:
                self._execute_ready_tasks()
                self._reschedule_cron_tasks()
                time.sleep(1)  # Check every second
            except Exception as e:
                print(f"Error in scheduler loop: {e}")

    def _execute_ready_tasks(self):
        """Execute tasks that are ready to run."""
        now = datetime.now()

        with self.lock:
            ready_tasks = []
            for task_id, task in self.tasks.items():
                if (task.status == TaskStatus.PENDING and
                    task.scheduled_time <= now):
                    ready_tasks.append(task)

        for task in ready_tasks:
            self._execute_task(task)

    def _reschedule_cron_tasks(self):
        """Reschedule recurring cron tasks that have completed."""
        now = datetime.now()

        with self.lock:
            completed_cron_tasks = []
            for task_id, task in self.cron_tasks.items():
                # If task completed, schedule the next occurrence
                if (task_id in self.tasks and
                    self.tasks[task_id].status == TaskStatus.COMPLETED and
                    task.schedule):  # Has a cron schedule

                    # Calculate next run time
                    next_run = self._get_next_cron_time(task.schedule)
                    if next_run > now:  # Only if it's in the future
                        # Update the task with new scheduled time
                        task.scheduled_time = next_run
                        task.status = TaskStatus.PENDING
                        self.tasks[task_id] = task

                        # Persist the updated task
                        self._persist_task(task)

                        completed_cron_tasks.append(task_id)

    def _execute_task(self, task: ScheduledTask):
        """Execute a single task asynchronously."""
        task.status = TaskStatus.RUNNING

        def run_and_update():
            try:
                # Execute the task function
                result = task.function(*task.args, **task.kwargs)

                # Update task status
                with self.lock:
                    task.result = result
                    task.status = TaskStatus.COMPLETED
                    self._persist_task(task)
            except Exception as e:
                # Handle task failure
                with self.lock:
                    task.error = str(e)
                    task.retry_count += 1

                    if task.retry_count < task.max_retries:
                        # Reschedule for retry
                        task.status = TaskStatus.PENDING
                        task.scheduled_time = datetime.now() + timedelta(minutes=task.retry_count * 5)  # Exponential backoff
                    else:
                        task.status = TaskStatus.FAILED

                    self._persist_task(task)

        # Submit the task to the executor
        self.executor.submit(run_and_update)

    def _parse_schedule(self, schedule: str) -> datetime:
        """
        Parse a schedule string into a datetime.

        Args:
            schedule: Either a cron expression or ISO format datetime string

        Returns:
            DateTime object representing when the task should run
        """
        try:
            # Try to parse as ISO format datetime first
            return datetime.fromisoformat(schedule.replace('Z', '+00:00'))
        except ValueError:
            # If that fails, treat as cron expression and get next run time
            return self._get_next_cron_time(schedule)

    def _get_next_cron_time(self, cron_expression: str) -> datetime:
        """
        Get the next execution time for a cron expression.

        Args:
            cron_expression: Cron expression

        Returns:
            Next execution time as datetime
        """
        now = datetime.now()
        cron = croniter.croniter(cron_expression, now)
        return cron.get_next(datetime)

    def _persist_task(self, task: ScheduledTask) -> bool:
        """Persist a task to the vault."""
        try:
            # Create an item for the task
            item = Item(
                content=self._serialize_task(task),
                title=f"Scheduler Task: {task.name}",
                source="task_scheduler",
                category=CategoryType.BUSINESS
            )
            item.tags.extend(["scheduler", "task"] + task.tags)

            # Save to the scheduled_tasks directory in the vault
            task_file_path = self.vault_manager.save_item(item, "scheduled_tasks")

            return task_file_path is not None
        except Exception as e:
            print(f"Error persisting task {task.id}: {e}")
            return False

    def _serialize_task(self, task: ScheduledTask) -> str:
        """Serialize a task to a string format."""
        task_dict = {
            "id": task.id,
            "name": task.name,
            "schedule": task.schedule,
            "created_at": task.created_at.isoformat(),
            "scheduled_time": task.scheduled_time.isoformat(),
            "status": task.status.value,
            "priority": task.priority.value,
            "max_retries": task.max_retries,
            "retry_count": task.retry_count,
            "result": str(task.result) if task.result else None,
            "error": task.error,
            "tags": task.tags,
            "execution_history": getattr(task, 'execution_history', [])
        }
        return json.dumps(task_dict, indent=2, default=str)

    def _deserialize_task(self, task_data: dict) -> ScheduledTask:
        """Deserialize a task from a dictionary."""
        # Create a minimal function for restored tasks - this would need to be replaced
        # with the actual function when the task is restored
        def placeholder_func():
            raise NotImplementedError("This task was restored from persistence and needs its function reassigned")

        task = ScheduledTask(
            id=task_data["id"],
            name=task_data["name"],
            function=placeholder_func,
            args=task_data.get("args", ()),
            kwargs=task_data.get("kwargs", {}),
            schedule=task_data["schedule"],
            created_at=datetime.fromisoformat(task_data["created_at"]),
            scheduled_time=datetime.fromisoformat(task_data["scheduled_time"]),
            status=TaskStatus(task_data["status"]),
            priority=TaskPriority(task_data["priority"]),
            max_retries=task_data["max_retries"],
            retry_count=task_data["retry_count"],
            result=task_data.get("result"),
            error=task_data.get("error"),
            tags=task_data.get("tags", [])
        )

        # Restore execution history if present
        if "execution_history" in task_data:
            task.execution_history = task_data["execution_history"]

        return task

    def _load_persisted_tasks(self):
        """Load any persisted tasks from the vault."""
        scheduled_tasks_dir = Path(self.vault_manager.vault_path) / "scheduled_tasks"
        if scheduled_tasks_dir.exists():
            for file_path in scheduled_tasks_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        task_data = json.loads(content)

                        task = self._deserialize_task(task_data)

                        with self.lock:
                            self.tasks[task.id] = task

                            # If it's a cron task and still pending, add to cron tasks
                            if task.schedule and task.status in [TaskStatus.PENDING, TaskStatus.RUNNING]:
                                self.cron_tasks[task.id] = task

                except Exception as e:
                    print(f"Error loading persisted task from {file_path}: {e}")

    def recover_interrupted_tasks(self):
        """
        Recover tasks that were interrupted during execution (e.g., due to shutdown).
        This looks for tasks that were marked as running but may not have completed.
        """
        with self.lock:
            interrupted_tasks = []
            for task_id, task in self.tasks.items():
                if task.status == TaskStatus.RUNNING:
                    # This task was running when the scheduler stopped
                    # Mark it for rerun or cancellation based on policy
                    interrupted_tasks.append(task)

        # For now, we'll reset these tasks to pending so they can be retried
        for task in interrupted_tasks:
            print(f"Recovering interrupted task: {task.name} (ID: {task.id})")
            with self.lock:
                task.status = TaskStatus.PENDING
                task.retry_count += 1  # Count this as a retry attempt
                task.error = f"Task was interrupted during execution, recovering. Previous error: {task.error}"

                # Persist the recovered task
                self._persist_task(task)

    def checkpoint_state(self) -> str:
        """
        Create a checkpoint of the current scheduler state.

        Returns:
            Path to the checkpoint file
        """
        state = {
            "timestamp": datetime.now().isoformat(),
            "tasks": {tid: {
                "id": t.id,
                "name": t.name,
                "status": t.status.value,
                "scheduled_time": t.scheduled_time.isoformat(),
                "priority": t.priority.value,
                "retry_count": t.retry_count,
                "error": t.error
            } for tid, t in self.tasks.items()},
            "stats": self.get_task_queue_stats()
        }

        checkpoint_dir = Path(self.vault_manager.vault_path) / "checkpoints"
        checkpoint_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        checkpoint_file = checkpoint_dir / f"scheduler_checkpoint_{timestamp}.json"

        with open(checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2)

        return str(checkpoint_file)

    def restore_from_checkpoint(self, checkpoint_file: str) -> bool:
        """
        Restore scheduler state from a checkpoint file.

        Args:
            checkpoint_file: Path to the checkpoint file

        Returns:
            True if restoration was successful, False otherwise
        """
        try:
            with open(checkpoint_file, 'r', encoding='utf-8') as f:
                state = json.load(f)

            # For now, we just log the restoration attempt
            # Actual restoration would require reassigning functions to tasks
            print(f"Restoring scheduler state from checkpoint: {checkpoint_file}")
            print(f"Checkpoint timestamp: {state['timestamp']}")
            print(f"Tasks in checkpoint: {len(state['tasks'])}")

            # Reload all persisted tasks
            self._load_persisted_tasks()

            return True
        except Exception as e:
            print(f"Error restoring from checkpoint {checkpoint_file}: {e}")
            return False

    def get_recovery_report(self) -> Dict[str, Any]:
        """
        Get a report on tasks that may need recovery.

        Returns:
            Dictionary with recovery information
        """
        recovery_info = {
            "total_tasks": len(self.tasks),
            "interrupted_tasks": 0,
            "failed_tasks": 0,
            "recoverable_tasks": 0,
            "tasks_needing_attention": []
        }

        for task_id, task in self.tasks.items():
            if task.status == TaskStatus.RUNNING:
                recovery_info["interrupted_tasks"] += 1
                recovery_info["tasks_needing_attention"].append({
                    "id": task.id,
                    "name": task.name,
                    "status": task.status.value
                })
            elif task.status == TaskStatus.FAILED and task.retry_count < task.max_retries:
                recovery_info["recoverable_tasks"] += 1
                recovery_info["tasks_needing_attention"].append({
                    "id": task.id,
                    "name": task.name,
                    "status": task.status.value,
                    "retry_count": task.retry_count,
                    "max_retries": task.max_retries
                })
            elif task.status == TaskStatus.FAILED:
                recovery_info["failed_tasks"] += 1

        return recovery_info

    def get_task_queue_stats(self) -> Dict[str, int]:
        """
        Get statistics about the task queue.

        Returns:
            Dictionary with task statistics
        """
        stats = {
            "total_tasks": len(self.tasks),
            "pending": 0,
            "running": 0,
            "completed": 0,
            "failed": 0,
            "cancelled": 0
        }

        for task in self.tasks.values():
            stats[task.status.value] += 1

        return stats

    def cleanup_completed_tasks(self, retain_last_n: int = 10) -> int:
        """
        Clean up old completed tasks to free memory.

        Args:
            retain_last_n: Number of completed tasks to keep

        Returns:
            Number of tasks removed
        """
        completed_tasks = self.get_completed_tasks()

        # Sort by completion time (assuming they were completed in chronological order)
        completed_tasks.sort(key=lambda t: t.scheduled_time, reverse=True)

        # Keep only the last N completed tasks
        tasks_to_remove = completed_tasks[retain_last_n:]

        with self.lock:
            for task in tasks_to_remove:
                del self.tasks[task.id]

                # Also remove from cron tasks if it's there
                if task.id in self.cron_tasks:
                    del self.cron_tasks[task.id]

        return len(tasks_to_remove)


# Example usage and testing
if __name__ == "__main__":
    import time

    def sample_task(name: str, delay: int = 0):
        """Sample task function for testing."""
        print(f"Executing task: {name}")
        if delay > 0:
            time.sleep(delay)
        print(f"Completed task: {name}")
        return f"Result of {name}"

    print("Task Scheduler Example")
    print("=" * 40)

    # Example usage would go here, but we need a vault manager
    print("""
# Example usage:
vault = VaultManager(Path("./vault"))  # Real instantiation
scheduler = TaskScheduler(vault)

# Schedule a one-time task
task_id = scheduler.schedule_task(
    name="Send weekly report",
    function=sample_task,
    args=("Weekly Report", 1),
    schedule="2026-01-21T10:00:00",  # Specific time
    priority=TaskPriority.HIGH
)

# Schedule a recurring task using cron
cron_task_id = scheduler.schedule_cron_task(
    name="Daily backup",
    function=sample_task,
    args=("Backup", 0),
    cron_expression="0 2 * * *"  # Daily at 2 AM
)

# Start the scheduler
scheduler.start()

# Later, stop the scheduler
# scheduler.stop()
""")