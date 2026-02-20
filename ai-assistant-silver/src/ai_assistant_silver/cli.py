import click
import json
from pathlib import Path
from rich.console import Console
from rich.table import Table
from datetime import datetime

from .models import Item, CategoryType
from .vault_manager import VaultManager
from .dashboard import DashboardGenerator
from .status_tracker import StatusTracker
from .skills.plan_generator import PlanGeneratorSkill
from .plan_dashboard import PlanDashboard

console = Console()

@click.group()
def cli():
    """Silver-tier Functional AI Assistant CLI."""
    pass

@cli.command()
def status():
    """Show vault status."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    # Use the vault manager to get accurate counts
    vault_mgr = VaultManager(vault_path)
    counts = vault_mgr.get_item_count_by_directory()

    table = Table(title="Vault Status")
    table.add_column("Directory")
    table.add_column("Count")

    # Show all directories with their counts
    for dir_name, count in counts.items():
        table.add_row(dir_name.title(), str(count))

    console.print(table)

@cli.command()
@click.option('--content', '-c', prompt='Content', help='Content of the item to add')
@click.option('--priority', '-p', default=1, type=click.IntRange(1, 5), help='Priority level (1-5)')
@click.option('--category', '-cat', type=click.Choice(['email', 'business', 'study', 'personal']), help='Category of the item')
@click.option('--tags', '-t', multiple=True, help='Tags for the item')
def add(content, priority, category, tags):
    """Add item to Inbox."""
    vault_path = Path("vault")

    # Create vault manager
    vault_mgr = VaultManager(vault_path)

    # Convert category string to enum if provided
    category_enum = None
    if category:
        category_enum = CategoryType(category)

    # Create the item
    item = Item(
        content=content,
        priority=priority,
        category=category_enum,
        tags=list(tags) if tags else [],
        source="cli"
    )

    # Save the item to the vault
    filename = vault_mgr.save_item(item, 'inbox')

    console.print(f"[green]Added to Inbox: {item.id}[/green]")
    console.print(f"Content: {content[:50]}{'...' if len(content) > 50 else ''}")
    console.print(f"Priority: {priority}")
    if category:
        console.print(f"Category: {category}")

@cli.command()
def dashboard():
    """Generate and display the dashboard."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    # Create vault manager and dashboard generator
    vault_mgr = VaultManager(vault_path)
    dashboard_gen = DashboardGenerator(vault_mgr, vault_path / "Dashboard.md")

    # Generate and save the dashboard
    dashboard_gen.save_dashboard()

    console.print("[green]Dashboard generated successfully![/green]")
    console.print(f"Path: {vault_path / 'Dashboard.md'}")

@cli.command()
def list_items():
    """List items in the vault."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)

    table = Table(title="Vault Items")
    table.add_column("ID")
    table.add_column("Content Preview")
    table.add_column("Status")
    table.add_column("Priority")
    table.add_column("Directory")

    # Get items from all directories
    for dir_name in ['inbox', 'needs_action', 'done', 'plans', 'approvals']:
        items = vault_mgr.list_items(dir_name)
        for item in items:
            table.add_row(
                item.id[:8] + "...",  # Shortened ID
                item.content[:30] + "..." if len(item.content) > 30 else item.content,
                item.status.value,
                str(item.priority),
                dir_name.title()
            )

    console.print(table)

@cli.command()
@click.argument('item_id', type=str)
@click.argument('source_dir', type=click.Choice(['inbox', 'needs_action', 'done', 'plans', 'approvals']))
@click.argument('dest_dir', type=click.Choice(['inbox', 'needs_action', 'done', 'plans', 'approvals']))
def move(item_id, source_dir, dest_dir):
    """Move an item from source directory to destination directory."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)

    try:
        success = vault_mgr.move_item(item_id, source_dir, dest_dir)
        if success:
            console.print(f"[green]Successfully moved item {item_id} from {source_dir} to {dest_dir}[/green]")
        else:
            console.print(f"[red]Failed to move item {item_id}. Check if the item exists in {source_dir}.[/red]")
    except Exception as e:
        console.print(f"[red]Error moving item {item_id}: {str(e)}[/red]")

@cli.command()
@click.argument('item_id', type=str)
@click.option('--directory', '-d', type=click.Choice(['inbox', 'needs_action', 'done', 'plans', 'approvals']),
              default=None, help='Directory to search in. If not specified, searches all directories.')
def view(item_id, directory):
    """View details and metadata of a specific item."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)

    item = None

    if directory:
        # Look in specific directory
        item = vault_mgr.load_item(item_id, directory)
    else:
        # Search in all directories
        for dir_name in ['inbox', 'needs_action', 'done', 'plans', 'approvals']:
            item = vault_mgr.load_item(item_id, dir_name)
            if item:
                break

    if not item:
        console.print(f"[red]Item {item_id} not found.[/red]")
        return

    console.print(f"[bold]Item Details: {item.id}[/bold]")
    console.print(f"\n[bold]Content:[/bold]")
    console.print(f"{item.content}")

    console.print(f"\n[bold]Metadata:[/bold]")
    console.print(f"  Status: {item.status.value}")
    console.print(f"  Priority: {item.priority}")
    console.print(f"  Category: {item.category.value if item.category else 'None'}")
    console.print(f"  Source: {item.source or 'Unknown'}")
    console.print(f"  Tags: {', '.join(item.tags) if item.tags else 'None'}")
    console.print(f"  Created: {item.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    console.print(f"  Updated: {item.updated_at.strftime('%Y-%m-%d %H:%M:%S')}")
    if item.processed_at:
        console.print(f"  Processed: {item.processed_at.strftime('%Y-%m-%d %H:%M:%S')}")

@cli.command()
def report():
    """Generate a status report."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    tracker = StatusTracker(vault_mgr)

    report = tracker.generate_status_report()

    console.print(f"[bold]Status Report - {report.generated_at.strftime('%Y-%m-%d %H:%M:%S')}[/bold]")
    console.print(f"\n[bold]Summary:[/bold] {report.summary}")

    if report.alerts:
        console.print(f"\n[bold red]Alerts ({len(report.alerts)}):[/bold red]")
        for alert in report.alerts:
            console.print(f"  • {alert}")

    console.print(f"\n[bold]Metrics:[/bold]")
    for key, value in report.metrics.items():
        if isinstance(value, dict):
            console.print(f"  {key}:")
            for sub_key, sub_value in value.items():
                console.print(f"    {sub_key}: {sub_value}")
        else:
            console.print(f"  {key}: {value}")

@cli.command()
@click.option('--goal', '-g', prompt='Plan goal', help='Main goal of the plan')
@click.option('--description', '-d', prompt='Plan description', help='Detailed description')
@click.option('--priority', '-p', default=3, type=click.IntRange(1, 5), help='Priority level (1-5)')
@click.option('--days', type=int, help='Estimated days to complete')
@click.option('--tags', '-t', multiple=True, help='Tags for the plan')
@click.option('--approve', is_flag=True, help='Auto-approve the plan')
def create_plan(goal, description, priority, days, tags, approve):
    """Create a new plan in the Plans directory."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    # Generate plan with default steps
    plan = plan_gen.generate_plan(
        goal=goal,
        description=description,
        priority=priority,
        estimated_completion_days=days,
        tags=list(tags) if tags else []
    )

    # Save to vault
    filename = plan_gen.save_plan_to_vault(plan, auto_approve=approve)

    console.print(f"[green]Plan created successfully![/green]")
    console.print(f"  ID: {plan.id}")
    console.print(f"  File: {filename}")
    console.print(f"  Status: {plan.status.value}")
    console.print(f"  Steps: {len(plan.steps)}")

@cli.command()
@click.argument('plan_id', type=str)
def view_plan(plan_id):
    """View details of a specific plan."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    plan = plan_gen.load_plan_from_vault(plan_id)
    if not plan:
        console.print(f"[red]Plan {plan_id} not found.[/red]")
        return

    console.print(f"[bold]Plan: {plan.title}[/bold]")
    console.print(f"\n[bold]Details:[/bold]")
    console.print(f"  ID: {plan.id}")
    console.print(f"  Status: {plan.status.value}")
    console.print(f"  Priority: {plan.priority}/5")
    console.print(f"  Progress: {plan.progress_percentage:.1f}%")
    console.print(f"  Created: {plan.created_at.strftime('%Y-%m-%d %H:%M:%S')}")

    console.print(f"\n[bold]Goal:[/bold]")
    console.print(f"  {plan.goal}")

    console.print(f"\n[bold]Description:[/bold]")
    console.print(f"  {plan.description}")

    console.print(f"\n[bold]Steps ({len(plan.steps)}):[/bold]")
    for idx, step in enumerate(plan.steps, 1):
        status_icon = "✅" if step.status.value == "completed" else "⬜"
        console.print(f"  {idx}. {status_icon} {step.description} (~{step.estimated_duration_minutes}min)")

@cli.command()
def list_plans():
    """List all plans in the Plans directory."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    plans = plan_gen.list_plans()

    if not plans:
        console.print("[yellow]No plans found.[/yellow]")
        return

    table = Table(title="Plans")
    table.add_column("ID")
    table.add_column("Title")
    table.add_column("Status")
    table.add_column("Progress")
    table.add_column("Priority")
    table.add_column("Created")

    for plan in plans:
        table.add_row(
            plan.id[:8] + "...",
            plan.title[:30] + "..." if len(plan.title) > 30 else plan.title,
            plan.status.value,
            f"{plan.progress_percentage:.0f}%",
            str(plan.priority),
            plan.created_at.strftime('%Y-%m-%d')
        )

    console.print(table)

@cli.command()
@click.argument('plan_id', type=str)
@click.argument('step_index', type=int)
@click.option('--status', '-s', type=click.Choice(['completed', 'failed', 'skipped']),
              default='completed', help='New status for the step')
def update_plan_step(plan_id, step_index, status):
    """Update the status of a specific step in a plan."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    plan = plan_gen.load_plan_from_vault(plan_id)
    if not plan:
        console.print(f"[red]Plan {plan_id} not found.[/red]")
        return

    if step_index < 1 or step_index > len(plan.steps):
        console.print(f"[red]Invalid step index. Plan has {len(plan.steps)} steps.[/red]")
        return

    step = plan.steps[step_index - 1]
    success = plan_gen.update_plan_status(plan_id, step.id, status)

    if success:
        console.print(f"[green]Step {step_index} marked as {status}[/green]")
        updated_plan = plan_gen.load_plan_from_vault(plan_id)
        if updated_plan:
            console.print(f"Plan progress: {updated_plan.progress_percentage:.1f}%")
    else:
        console.print(f"[red]Failed to update step.[/red]")

@cli.command()
def plan_dashboard():
    """Generate and display the plan dashboard."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_dash = PlanDashboard(vault_mgr, vault_path / "Plans" / "Dashboard.md")

    # Generate dashboard content
    dashboard_content = plan_dash.generate_plan_dashboard()

    console.print("[bold]Plan Dashboard[/bold]")
    console.print(dashboard_content)

    console.print("[green]✓ Plan dashboard generated[/green]")

@cli.command()
@click.argument('plan_id', type=str)
def archive_plan(plan_id):
    """Archive a completed plan."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    if plan_gen.archive_plan(plan_id):
        console.print(f"[green]Plan {plan_id} archived successfully[/green]")
    else:
        console.print(f"[red]Failed to archive plan {plan_id}[/red]")

@cli.command()
@click.argument('plan_id', type=str)
def restore_plan(plan_id):
    """Restore a plan from archive."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    if plan_gen.restore_plan_from_archive(plan_id):
        console.print(f"[green]Plan {plan_id} restored successfully[/green]")
    else:
        console.print(f"[red]Failed to restore plan {plan_id}[/red]")

@cli.command()
@click.option('--days', type=int, default=30, help='Archive plans completed more than N days ago')
def cleanup_plans(days):
    """Archive old completed plans."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    count = plan_gen.cleanup_old_plans(days_threshold=days)
    console.print(f"[green]Archived {count} old plan(s)[/green]")

@cli.command()
def plan_stats():
    """Show plan statistics."""
    vault_path = Path("vault")
    if not vault_path.exists():
        console.print("[red]Vault directory not found.[/red]")
        return

    vault_mgr = VaultManager(vault_path)
    plan_gen = PlanGeneratorSkill(vault_mgr)

    stats = plan_gen.get_plan_statistics()

    console.print("[bold]Plan Statistics[/bold]")
    console.print(f"\nTotal Plans: {stats['total']}")
    console.print(f"  Draft: {stats['draft']}")
    console.print(f"  Approved: {stats['approved']}")
    console.print(f"  In Progress: {stats['in_progress']}")
    console.print(f"  Completed: {stats['completed']}")
    console.print(f"  Failed: {stats['failed']}")
    console.print(f"  Cancelled: {stats['cancelled']}")

    console.print(f"\nStep Statistics:")
    console.print(f"  Total Steps: {stats['total_steps']}")
    console.print(f"  Completed: {stats['completed_steps']}")
    progress_pct = (stats['completed_steps'] / stats['total_steps'] * 100) if stats['total_steps'] > 0 else 0
    console.print(f"  Progress: {progress_pct:.1f}%")
    console.print(f"  Estimated Time: {stats['total_estimated_minutes']} minutes (~{stats['total_estimated_minutes']//60}h)")

if __name__ == "__main__":
    cli()