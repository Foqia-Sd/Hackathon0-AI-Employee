"""
Rationale Recorder for documenting AI decision-making reasoning
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from enum import Enum


class DecisionType(str, Enum):
    """Types of decisions that are recorded."""
    CLASSIFICATION = "classification"
    ROUTING = "routing"
    PRIORITY_ASSIGNMENT = "priority_assignment"
    APPROVAL = "approval"
    SCHEDULING = "scheduling"
    CONTENT_GENERATION = "content_generation"
    PLAN_GENERATION = "plan_generation"
    STEP_COMPLETION = "step_completion"
    WORKFLOW_STATE = "workflow_state"
    RESOURCE_ALLOCATION = "resource_allocation"


class RationaleEntry:
    """A single rationale record."""

    def __init__(
        self,
        decision_type: DecisionType,
        decision: str,
        object_id: str,
        object_type: str,
    ):
        self.id = str(datetime.now().timestamp()).replace(".", "")
        self.timestamp = datetime.now()
        self.decision_type = decision_type
        self.decision = decision  # The actual decision made
        self.object_id = object_id  # ID of the object this decision applies to
        self.object_type = object_type  # Type of object (item, plan, etc.)
        self.rationale_points: List[str] = []
        self.alternatives_considered: List[Dict[str, Any]] = []
        self.confidence_score: Optional[float] = None
        self.supporting_data: Dict[str, Any] = {}
        self.risk_assessment: Optional[str] = None
        self.approver: Optional[str] = None
        self.approval_timestamp: Optional[datetime] = None

    def add_rationale_point(self, point: str):
        """Add a point supporting the decision."""
        self.rationale_points.append(point)

    def add_alternative(self, option: str, reason_not_chosen: str):
        """Record an alternative that was considered but not chosen."""
        self.alternatives_considered.append({
            "option": option,
            "reason_rejected": reason_not_chosen,
            "timestamp": datetime.now().isoformat(),
        })

    def set_confidence(self, score: float):
        """Set confidence score (0.0-1.0)."""
        if not (0.0 <= score <= 1.0):
            raise ValueError("Confidence score must be between 0.0 and 1.0")
        self.confidence_score = score

    def add_supporting_data(self, key: str, value: Any):
        """Add supporting data that informed the decision."""
        self.supporting_data[key] = value

    def set_risk_assessment(self, assessment: str):
        """Document any risks associated with this decision."""
        self.risk_assessment = assessment

    def approve(self, approver: str):
        """Mark the decision as approved by a human."""
        self.approver = approver
        self.approval_timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "decision_type": self.decision_type.value,
            "decision": self.decision,
            "object_id": self.object_id,
            "object_type": self.object_type,
            "rationale_points": self.rationale_points,
            "alternatives_considered": self.alternatives_considered,
            "confidence_score": self.confidence_score,
            "supporting_data": self.supporting_data,
            "risk_assessment": self.risk_assessment,
            "approver": self.approver,
            "approval_timestamp": self.approval_timestamp.isoformat() if self.approval_timestamp else None,
        }

    def to_markdown(self) -> str:
        """Convert to markdown format for human reading."""
        lines = [
            f"# {self.decision_type.value.replace('_', ' ').title()} Decision",
            "",
            f"**ID**: `{self.id}`",
            f"**Timestamp**: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Object**: {self.object_type}:{self.object_id}",
            "",
            f"## Decision",
            "",
            f"{self.decision}",
            "",
        ]

        # Confidence
        if self.confidence_score is not None:
            confidence_pct = self.confidence_score * 100
            lines.extend([
                f"## Confidence",
                "",
                f"{confidence_pct:.1f}%",
                "",
            ])

        # Rationale points
        if self.rationale_points:
            lines.extend([
                "## Rationale",
                ""
            ])
            for i, point in enumerate(self.rationale_points, 1):
                lines.append(f"{i}. {point}")
            lines.append("")

        # Alternatives
        if self.alternatives_considered:
            lines.extend([
                "## Alternatives Considered",
                ""
            ])
            for alt in self.alternatives_considered:
                lines.append(f"### {alt['option']}")
                lines.append(f"**Why Not Chosen**: {alt['reason_rejected']}")
                lines.append("")

        # Supporting data
        if self.supporting_data:
            lines.extend([
                "## Supporting Data",
                "",
                "```json",
                json.dumps(self.supporting_data, indent=2, default=str),
                "```",
                "",
            ])

        # Risk assessment
        if self.risk_assessment:
            lines.extend([
                "## Risk Assessment",
                "",
                self.risk_assessment,
                "",
            ])

        # Approval
        if self.approver:
            lines.extend([
                "## Approval",
                "",
                f"**Approved by**: {self.approver}",
                f"**Approved at**: {self.approval_timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
                "",
            ])

        return "\n".join(lines)


class RationaleRecorder:
    """
    Records rationale for all AI decision-making.
    Enables traceability and explainability of decisions.
    """

    def __init__(self, records_dir: Optional[Path] = None):
        self.records_dir = records_dir or Path("vault/Decision_Rationale")
        self.records_dir.mkdir(parents=True, exist_ok=True)
        self.entries: List[RationaleEntry] = []

    def record_decision(
        self,
        decision_type: DecisionType,
        decision: str,
        object_id: str,
        object_type: str,
        rationale_points: List[str],
        confidence: Optional[float] = None,
        supporting_data: Optional[Dict[str, Any]] = None,
    ) -> RationaleEntry:
        """
        Record a decision with its rationale.

        Args:
            decision_type: Type of decision
            decision: The decision made
            object_id: ID of the object this applies to
            object_type: Type of object
            rationale_points: List of reasons supporting the decision
            confidence: Confidence score (0.0-1.0)
            supporting_data: Data that informed the decision

        Returns:
            The created RationaleEntry
        """
        entry = RationaleEntry(
            decision_type=decision_type,
            decision=decision,
            object_id=object_id,
            object_type=object_type,
        )

        for point in rationale_points:
            entry.add_rationale_point(point)

        if confidence is not None:
            entry.set_confidence(confidence)

        if supporting_data:
            for key, value in supporting_data.items():
                entry.add_supporting_data(key, value)

        self.entries.append(entry)
        self._persist_entry(entry)

        return entry

    def record_classification_decision(
        self,
        item_id: str,
        classified_as: str,
        confidence: float,
        rationale_points: List[str],
        alternatives: Optional[Dict[str, str]] = None,
    ) -> RationaleEntry:
        """Record a classification decision."""
        entry = self.record_decision(
            decision_type=DecisionType.CLASSIFICATION,
            decision=f"Classified as: {classified_as}",
            object_id=item_id,
            object_type="item",
            rationale_points=rationale_points,
            confidence=confidence,
        )

        if alternatives:
            for option, reason in alternatives.items():
                entry.add_alternative(option, reason)

        self._persist_entry(entry)
        return entry

    def record_priority_decision(
        self,
        item_id: str,
        priority_assigned: int,
        rationale_points: List[str],
        confidence: float,
    ) -> RationaleEntry:
        """Record a priority assignment decision."""
        return self.record_decision(
            decision_type=DecisionType.PRIORITY_ASSIGNMENT,
            decision=f"Priority assigned: {priority_assigned}/5",
            object_id=item_id,
            object_type="item",
            rationale_points=rationale_points,
            confidence=confidence,
        )

    def record_routing_decision(
        self,
        item_id: str,
        routed_to: str,
        rationale_points: List[str],
        confidence: float,
    ) -> RationaleEntry:
        """Record a routing decision."""
        return self.record_decision(
            decision_type=DecisionType.ROUTING,
            decision=f"Routed to: {routed_to}",
            object_id=item_id,
            object_type="item",
            rationale_points=rationale_points,
            confidence=confidence,
        )

    def get_rationale_for_object(self, object_id: str) -> List[RationaleEntry]:
        """Get all rationale entries for a specific object."""
        return [e for e in self.entries if e.object_id == object_id]

    def get_rationale_by_type(self, decision_type: DecisionType) -> List[RationaleEntry]:
        """Get all rationale entries of a specific decision type."""
        return [e for e in self.entries if e.decision_type == decision_type]

    def generate_decision_audit_trail(self, object_id: str) -> str:
        """Generate a markdown audit trail of all decisions for an object."""
        entries = self.get_rationale_for_object(object_id)

        lines = [
            f"# Decision Audit Trail for {object_id}",
            "",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Total Decisions: {len(entries)}",
            "",
        ]

        for entry in sorted(entries, key=lambda e: e.timestamp):
            lines.append(f"## {entry.decision_type.value.replace('_', ' ').title()}")
            lines.append(f"**Time**: {entry.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append(f"**Decision**: {entry.decision}")

            if entry.confidence_score is not None:
                lines.append(f"**Confidence**: {entry.confidence_score * 100:.0f}%")

            if entry.rationale_points:
                lines.append("**Rationale**:")
                for point in entry.rationale_points:
                    lines.append(f"- {point}")

            lines.append("")

        return "\n".join(lines)

    def save_decision_audit_trail(self, object_id: str) -> str:
        """Save decision audit trail to disk."""
        audit_trail = self.generate_decision_audit_trail(object_id)

        trail_path = self.records_dir / f"audit_trail_{object_id}.md"
        trail_path.write_text(audit_trail, encoding='utf-8')

        return str(trail_path)

    def generate_decision_summary(self) -> str:
        """Generate a summary of all recorded decisions."""
        lines = [
            "# Decision Summary",
            "",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"## Statistics",
            "",
            f"Total Decisions Recorded: {len(self.entries)}",
            "",
        ]

        # Group by decision type
        by_type = {}
        for entry in self.entries:
            decision_type = entry.decision_type.value
            if decision_type not in by_type:
                by_type[decision_type] = []
            by_type[decision_type].append(entry)

        lines.append("### By Decision Type")
        lines.append("")

        for decision_type in sorted(by_type.keys()):
            entries = by_type[decision_type]
            avg_confidence = sum(e.confidence_score for e in entries if e.confidence_score) / len([e for e in entries if e.confidence_score]) if [e for e in entries if e.confidence_score] else None

            lines.append(f"- **{decision_type.replace('_', ' ').title()}**: {len(entries)} decisions")
            if avg_confidence:
                lines.append(f"  - Average Confidence: {avg_confidence * 100:.0f}%")

        lines.append("")

        # Recent decisions
        recent = sorted(self.entries, key=lambda e: e.timestamp, reverse=True)[:10]
        lines.extend([
            "### Recent Decisions",
            ""
        ])

        for entry in recent:
            lines.append(f"- [{entry.timestamp.strftime('%H:%M:%S')}] {entry.decision_type.value}: {entry.decision[:60]}")

        return "\n".join(lines)

    def save_decision_summary(self) -> str:
        """Save decision summary to disk."""
        summary = self.generate_decision_summary()

        summary_path = self.records_dir / "SUMMARY.md"
        summary_path.write_text(summary, encoding='utf-8')

        return str(summary_path)

    def _persist_entry(self, entry: RationaleEntry):
        """Save entry to disk."""
        # Save as JSON
        json_filename = f"{entry.id}_rationale.json"
        json_path = self.records_dir / json_filename
        json_path.write_text(json.dumps(entry.to_dict(), default=str, indent=2), encoding='utf-8')

        # Save as Markdown
        md_filename = f"{entry.id}_rationale.md"
        md_path = self.records_dir / md_filename
        md_path.write_text(entry.to_markdown(), encoding='utf-8')

        return json_filename
