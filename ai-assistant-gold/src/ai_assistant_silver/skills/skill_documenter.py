"""
SkillDocumenter - Adds documentation generation capabilities to skills
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import json


class SkillExecutionLog:
    """Records execution details for documentation and audit trails."""

    def __init__(self, skill_name: str, operation: str, input_data: Dict[str, Any]):
        self.skill_name = skill_name
        self.operation = operation
        self.input_data = input_data
        self.output_data: Dict[str, Any] = {}
        self.timestamp_start = datetime.now()
        self.timestamp_end: Optional[datetime] = None
        self.status = "running"  # running, success, failed
        self.error_message: Optional[str] = None
        self.rationale: str = ""
        self.decisions: List[Dict[str, str]] = []

    def complete(self, output_data: Dict[str, Any], status: str = "success", error: Optional[str] = None):
        """Mark the execution as complete."""
        self.output_data = output_data
        self.timestamp_end = datetime.now()
        self.status = status
        self.error_message = error

    def add_decision(self, decision: str, rationale: str):
        """Record a decision made during execution."""
        self.decisions.append({
            "decision": decision,
            "rationale": rationale,
            "timestamp": datetime.now().isoformat()
        })

    def set_rationale(self, rationale: str):
        """Set the overall rationale for this execution."""
        self.rationale = rationale

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        duration_seconds = 0
        if self.timestamp_end:
            duration_seconds = int((self.timestamp_end - self.timestamp_start).total_seconds())

        return {
            "skill": self.skill_name,
            "operation": self.operation,
            "status": self.status,
            "timestamp_start": self.timestamp_start.isoformat(),
            "timestamp_end": self.timestamp_end.isoformat() if self.timestamp_end else None,
            "duration_seconds": duration_seconds,
            "input": self.input_data,
            "output": self.output_data,
            "rationale": self.rationale,
            "decisions": self.decisions,
            "error": self.error_message
        }

    def to_markdown(self) -> str:
        """Convert execution log to markdown format."""
        lines = [
            f"## {self.skill_name} - {self.operation}",
            "",
            f"**Status**: {self.status.upper()}",
            f"**Duration**: {(self.timestamp_end - self.timestamp_start).total_seconds():.1f}s" if self.timestamp_end else "In progress",
            f"**Timestamp**: {self.timestamp_start.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        if self.rationale:
            lines.extend([
                "### Rationale",
                "",
                self.rationale,
                "",
            ])

        if self.decisions:
            lines.extend([
                "### Decisions Made",
                ""
            ])
            for decision in self.decisions:
                lines.append(f"- **Decision**: {decision['decision']}")
                lines.append(f"  **Rationale**: {decision['rationale']}")
                lines.append("")

        if self.input_data:
            lines.extend([
                "### Input",
                "",
                "```json",
                json.dumps(self.input_data, indent=2, default=str),
                "```",
                "",
            ])

        if self.output_data:
            lines.extend([
                "### Output",
                "",
                "```json",
                json.dumps(self.output_data, indent=2, default=str),
                "```",
                "",
            ])

        if self.error_message:
            lines.extend([
                "### Error",
                "",
                f"```\n{self.error_message}\n```",
                "",
            ])

        return "\n".join(lines)


class SkillDocumenter:
    """Mixin class for adding documentation capabilities to skills."""

    def __init__(self, docs_dir: Optional[Path] = None):
        self.docs_dir = docs_dir or Path("vault/Skill_Logs")
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self.execution_logs: List[SkillExecutionLog] = []

    def create_execution_log(self, operation: str, input_data: Dict[str, Any]) -> SkillExecutionLog:
        """Create a new execution log."""
        log = SkillExecutionLog(self.__class__.__name__, operation, input_data)
        self.execution_logs.append(log)
        return log

    def save_execution_log(self, log: SkillExecutionLog) -> str:
        """Save an execution log to disk."""
        # Create skill-specific directory
        skill_dir = self.docs_dir / self.__class__.__name__
        skill_dir.mkdir(parents=True, exist_ok=True)

        # Save as JSON
        json_filename = f"{datetime.now().isoformat().replace(':', '-')}.json"
        json_path = skill_dir / json_filename
        json_path.write_text(json.dumps(log.to_dict(), default=str, indent=2), encoding='utf-8')

        # Save as Markdown
        md_filename = f"{datetime.now().isoformat().replace(':', '-')}.md"
        md_path = skill_dir / md_filename
        md_path.write_text(log.to_markdown(), encoding='utf-8')

        return str(json_path)

    def generate_skill_summary(self) -> str:
        """Generate a summary of skill usage and decisions."""
        lines = [
            f"# {self.__class__.__name__} Usage Summary",
            "",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"## Statistics",
            "",
            f"- Total Executions: {len(self.execution_logs)}",
            f"- Successful: {sum(1 for log in self.execution_logs if log.status == 'success')}",
            f"- Failed: {sum(1 for log in self.execution_logs if log.status == 'failed')}",
            "",
        ]

        # Group by operation
        operations = {}
        for log in self.execution_logs:
            if log.operation not in operations:
                operations[log.operation] = []
            operations[log.operation].append(log)

        lines.extend([
            "## Operations",
            ""
        ])

        for operation, logs in operations.items():
            success_count = sum(1 for log in logs if log.status == 'success')
            lines.extend([
                f"### {operation}",
                f"- Executions: {len(logs)}",
                f"- Success Rate: {success_count/len(logs)*100:.1f}%",
                ""
            ])

        # Recent decisions
        all_decisions = []
        for log in self.execution_logs:
            all_decisions.extend(log.decisions)

        if all_decisions:
            lines.extend([
                "## Recent Decisions",
                ""
            ])
            for decision in all_decisions[-10:]:  # Last 10 decisions
                lines.append(f"- **{decision['decision']}**")
                lines.append(f"  Rationale: {decision['rationale']}")
                lines.append("")

        return "\n".join(lines)

    def save_skill_summary(self) -> str:
        """Save skill summary to disk."""
        skill_dir = self.docs_dir / self.__class__.__name__
        skill_dir.mkdir(parents=True, exist_ok=True)

        summary_path = skill_dir / "SUMMARY.md"
        summary_path.write_text(self.generate_skill_summary(), encoding='utf-8')

        return str(summary_path)


class EnhancedClassifier(SkillDocumenter):
    """Classifier with documentation enhancements."""

    def __init__(self):
        # Must call parent __init__ separately since this is a mixin
        pass

    def document_classification(self, item, result) -> Dict[str, Any]:
        """Document a classification decision."""
        doc = {
            "item_id": item.id,
            "item_content_preview": item.content[:100],
            "classified_as": result.category.value,
            "confidence": result.confidence.value,
            "reason": result.reason,
            "priority_assigned": result.priority,
            "timestamp": datetime.now().isoformat(),
        }
        return doc


class EnhancedInboxProcessor(SkillDocumenter):
    """InboxProcessor with documentation enhancements."""

    def document_processing(self, item, processed_data) -> Dict[str, Any]:
        """Document item processing."""
        doc = {
            "item_id": item.id,
            "source": item.source,
            "original_content_length": len(item.content),
            "processed_content_length": len(processed_data.get("content", "")),
            "extracted_metadata": processed_data.get("metadata", {}),
            "timestamp": datetime.now().isoformat(),
        }
        return doc


class EnhancedContentDrafter(SkillDocumenter):
    """ContentDrafter with documentation enhancements."""

    def document_draft(self, prompt, draft_content) -> Dict[str, Any]:
        """Document content drafting."""
        doc = {
            "prompt": prompt,
            "output_length": len(draft_content),
            "content_preview": draft_content[:200],
            "timestamp": datetime.now().isoformat(),
        }
        return doc


class EnhancedScheduler(SkillDocumenter):
    """Scheduler with documentation enhancements."""

    def document_scheduling(self, task, schedule) -> Dict[str, Any]:
        """Document task scheduling."""
        doc = {
            "task_id": task.get("id", "unknown"),
            "scheduled_time": schedule.get("time", "unknown"),
            "frequency": schedule.get("frequency", "once"),
            "timestamp": datetime.now().isoformat(),
        }
        return doc
