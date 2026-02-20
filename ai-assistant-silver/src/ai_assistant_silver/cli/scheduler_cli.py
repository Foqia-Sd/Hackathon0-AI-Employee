"""
CLI commands for the scheduler skill for the Silver-tier Functional AI Assistant
"""

import click
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from ..skills.scheduler import TaskScheduler, TaskPriority
from ..vault_manager import VaultManager


@click.group()
def scheduler():
    """Scheduler commands for managing scheduled tasks."""
    pass


@scheduler.command()
@click.argument('name')
@click.argument('function_name')
@click.option('--schedule', '-s', help='Schedule in cron format or ISO datetime')
@click.option('--args', '-a', default='[]', help='JSON array of arguments for the function')
@click.option('--kwargs', '-k', default='{}', help='JSON object of keyword arguments for the function')
@click.option('--priority', '-p', default='MEDIUM', type=click.Choice(['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']),
              help='Priority of the task')
@click.option('--max-retries', '-r', default=3, help='Maximum number of retries for failed tasks')
@click.option('--tags', '-t', default='', help='Comma-separated list of tags')
def schedule(name, function_name, schedule, args, kwargs, priority, max_retries, tags):
    """Schedule a task to run at a specific time or according to a cron schedule."""
    try:
        # Parse arguments and keyword arguments
        args_list = json.loads(args)
        kwargs_dict = json.loads(kwargs)

        # Parse tags
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()] if tags else []

        # Convert priority string to enum
        priority_enum = TaskPriority[priority]

        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        # For CLI purposes, we'll create a mock function since we can't serialize actual functions
        # In a real implementation, this would map to predefined functions
        def mock_function(*func_args, **func_kwargs):
            print(f"Executing scheduled task: {name}")
            print(f"Arguments: {func_args}")
            print(f"Keyword arguments: {func_kwargs}")
            return f"Executed {name} successfully"

        # Schedule the task
        if schedule:
            # Check if it looks like a cron expression (contains spaces and special chars)
            if ' ' in schedule or '*' in schedule or '/' in schedule:
                task_id = scheduler_instance.schedule_cron_task(
                    name=name,
                    function=mock_function,
                    args=args_list,
                    kwargs=kwargs_dict,
                    cron_expression=schedule,
                    priority=priority_enum,
                    max_retries=max_retries,
                    tags=tag_list
                )
            else:
                # Treat as a one-time schedule
                task_id = scheduler_instance.schedule_task(
                    name=name,
                    function=mock_function,
                    args=args_list,
                    kwargs=kwargs_dict,
                    schedule=schedule,
                    priority=priority_enum,
                    max_retries=max_retries,
                    tags=tag_list
                )
        else:
            # Schedule to run immediately
            task_id = scheduler_instance.schedule_task(
                name=name,
                function=mock_function,
                args=args_list,
                kwargs=kwargs_dict,
                priority=priority_enum,
                max_retries=max_retries,
                tags=tag_list
            )

        click.echo(f"Task scheduled successfully with ID: {task_id}")

    except json.JSONDecodeError as e:
        click.echo(f"Error parsing JSON arguments: {e}")
    except KeyError as e:
        click.echo(f"Invalid priority: {e}")
    except Exception as e:
        click.echo(f"Error scheduling task: {e}")


@scheduler.command()
@click.argument('task_id')
def cancel(task_id):
    """Cancel a scheduled task."""
    try:
        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        # Cancel the task
        success = scheduler_instance.cancel_task(task_id)

        if success:
            click.echo(f"Task {task_id} cancelled successfully")
        else:
            click.echo(f"Failed to cancel task {task_id} - task not found or already executed")

    except Exception as e:
        click.echo(f"Error cancelling task: {e}")


@scheduler.command()
def list_tasks():
    """List all scheduled tasks."""
    try:
        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        # Get all tasks
        tasks = scheduler_instance.tasks

        if not tasks:
            click.echo("No scheduled tasks found.")
            return

        click.echo(f"Found {len(tasks)} scheduled tasks:")
        click.echo("-" * 80)

        for task_id, task in tasks.items():
            click.echo(f"ID: {task_id}")
            click.echo(f"Name: {task.name}")
            click.echo(f"Status: {task.status.value}")
            click.echo(f"Priority: {task.priority.name}")
            click.echo(f"Scheduled Time: {task.scheduled_time}")
            click.echo(f"Schedule: {task.schedule or 'One-time'}")
            click.echo(f"Tags: {', '.join(task.tags) if task.tags else 'None'}")
            click.echo("-" * 80)

    except Exception as e:
        click.echo(f"Error listing tasks: {e}")


@scheduler.command()
@click.argument('task_id')
def show(task_id):
    """Show details of a specific task."""
    try:
        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        # Get the task
        task = scheduler_instance.get_task(task_id)

        if not task:
            click.echo(f"Task {task_id} not found.")
            return

        click.echo(f"Task Details for ID: {task_id}")
        click.echo("=" * 40)
        click.echo(f"Name: {task.name}")
        click.echo(f"Status: {task.status.value}")
        click.echo(f"Priority: {task.priority.name}")
        click.echo(f"Created At: {task.created_at}")
        click.echo(f"Scheduled Time: {task.scheduled_time}")
        click.echo(f"Schedule: {task.schedule or 'One-time'}")
        click.echo(f"Max Retries: {task.max_retries}")
        click.echo(f"Retry Count: {task.retry_count}")
        click.echo(f"Tags: {', '.join(task.tags) if task.tags else 'None'}")
        if task.result:
            click.echo(f"Result: {task.result}")
        if task.error:
            click.echo(f"Error: {task.error}")

    except Exception as e:
        click.echo(f"Error showing task: {e}")


@scheduler.command()
def stats():
    """Show scheduler statistics."""
    try:
        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        # Get statistics
        stats = scheduler_instance.get_task_queue_stats()

        click.echo("Scheduler Statistics")
        click.echo("=" * 40)
        click.echo(f"Total Tasks: {stats['total_tasks']}")
        click.echo(f"Pending: {stats['pending']}")
        click.echo(f"Running: {stats['running']}")
        click.echo(f"Completed: {stats['completed']}")
        click.echo(f"Failed: {stats['failed']}")
        click.echo(f"Cancelled: {stats['cancelled']}")

        # Show recovery report
        recovery_report = scheduler_instance.get_recovery_report()
        click.echo("\nRecovery Information:")
        click.echo(f"Interrupted Tasks: {recovery_report['interrupted_tasks']}")
        click.echo(f"Failed Tasks: {recovery_report['failed_tasks']}")
        click.echo(f"Recoverable Tasks: {recovery_report['recoverable_tasks']}")

    except Exception as e:
        click.echo(f"Error getting statistics: {e}")


@scheduler.command()
def start():
    """Start the scheduler service."""
    try:
        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        # Start the scheduler
        scheduler_instance.start()

        click.echo("Scheduler started successfully.")
        click.echo("Scheduler is now running in the background.")

        # In a real implementation, we might want to keep this running
        # For CLI, we'll just confirm it started

    except Exception as e:
        click.echo(f"Error starting scheduler: {e}")


@scheduler.command()
@click.option('--checkpoint-file', '-c', help='Path to checkpoint file to restore from')
def recover(checkpoint_file):
    """Recover interrupted tasks or restore from checkpoint."""
    try:
        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        if checkpoint_file:
            # Restore from checkpoint
            success = scheduler_instance.restore_from_checkpoint(checkpoint_file)
            if success:
                click.echo(f"Successfully restored from checkpoint: {checkpoint_file}")
            else:
                click.echo(f"Failed to restore from checkpoint: {checkpoint_file}")
        else:
            # Recover interrupted tasks
            scheduler_instance.recover_interrupted_tasks()
            click.echo("Recovery process completed.")

        # Show recovery report
        recovery_report = scheduler_instance.get_recovery_report()
        click.echo(f"\nRecovery Report:")
        click.echo(f"Total Tasks: {recovery_report['total_tasks']}")
        click.echo(f"Interrupted Tasks: {recovery_report['interrupted_tasks']}")
        click.echo(f"Failed Tasks: {recovery_report['failed_tasks']}")
        click.echo(f"Recoverable Tasks: {recovery_report['recoverable_tasks']}")

    except Exception as e:
        click.echo(f"Error during recovery: {e}")


# Configuration-related commands
@scheduler.command()
def config():
    """Show scheduler configuration."""
    try:
        # Initialize vault manager
        vault_path = Path.cwd() / "vault"
        vault = VaultManager(vault_path)

        # Initialize scheduler
        scheduler_instance = TaskScheduler(vault)

        click.echo("Scheduler Configuration")
        click.echo("=" * 40)
        click.echo(f"Max Workers: {scheduler_instance.max_workers}")
        click.echo(f"Running: {scheduler_instance.running}")
        click.echo(f"Total Tasks in Queue: {len(scheduler_instance.tasks)}")
        click.echo(f"Cron Tasks: {len(scheduler_instance.cron_tasks)}")

    except Exception as e:
        click.echo(f"Error getting configuration: {e}")


if __name__ == '__main__':
    scheduler()