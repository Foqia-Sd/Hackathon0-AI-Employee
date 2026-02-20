"""
Traceability Linker for establishing relationships between items, plans, and decisions
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, asdict


@dataclass
class Link:
    """Represents a link between two objects."""
    source_id: str
    source_type: str  # item, plan, approval, decision, etc.
    target_id: str
    target_type: str
    link_type: str  # relates_to, generates, depends_on, approves, etc.
    description: str
    created_at: str
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

    def to_dict(self) -> Dict:
        return asdict(self)

    def to_markdown_line(self) -> str:
        return f"- {self.source_type}:{self.source_id} --[{self.link_type}]--> {self.target_type}:{self.target_id}: {self.description}"


class TraceabilityLinker:
    """
    Manages traceability links between items, plans, decisions, and approvals.
    Enables complete audit trails and impact analysis.
    """

    def __init__(self, links_dir: Optional[Path] = None):
        self.links_dir = links_dir or Path("vault/Traceability_Links")
        self.links_dir.mkdir(parents=True, exist_ok=True)
        self.links: Dict[str, List[Link]] = {}  # Keyed by source_id
        self._load_existing_links()

    def create_link(
        self,
        source_id: str,
        source_type: str,
        target_id: str,
        target_type: str,
        link_type: str,
        description: str,
        metadata: Optional[Dict] = None,
    ) -> Link:
        """
        Create a link between two objects.

        Args:
            source_id: ID of the source object
            source_type: Type of source (item, plan, etc.)
            target_id: ID of the target object
            target_type: Type of target
            link_type: Type of link (relates_to, generates, depends_on, etc.)
            description: Human-readable description
            metadata: Additional metadata

        Returns:
            The created Link
        """
        link = Link(
            source_id=source_id,
            source_type=source_type,
            target_id=target_id,
            target_type=target_type,
            link_type=link_type,
            description=description,
            created_at=datetime.now().isoformat(),
            metadata=metadata or {},
        )

        if source_id not in self.links:
            self.links[source_id] = []

        self.links[source_id].append(link)
        self._persist_link(link)

        return link

    def link_item_to_plan(self, item_id: str, plan_id: str, description: str = "") -> Link:
        """Link an item to a plan."""
        return self.create_link(
            source_id=item_id,
            source_type="item",
            target_id=plan_id,
            target_type="plan",
            link_type="associated_with",
            description=description or f"Item {item_id} is associated with plan {plan_id}",
        )

    def link_item_to_approval(self, item_id: str, approval_id: str, description: str = "") -> Link:
        """Link an item to an approval request."""
        return self.create_link(
            source_id=item_id,
            source_type="item",
            target_id=approval_id,
            target_type="approval",
            link_type="requires_approval",
            description=description or f"Item {item_id} requires approval {approval_id}",
        )

    def link_plan_to_approval(self, plan_id: str, approval_id: str, description: str = "") -> Link:
        """Link a plan to an approval request."""
        return self.create_link(
            source_id=plan_id,
            source_type="plan",
            target_id=approval_id,
            target_type="approval",
            link_type="requires_approval",
            description=description or f"Plan {plan_id} requires approval {approval_id}",
        )

    def link_item_to_decision(self, item_id: str, decision_id: str, description: str = "") -> Link:
        """Link an item to a decision record."""
        return self.create_link(
            source_id=item_id,
            source_type="item",
            target_id=decision_id,
            target_type="decision",
            link_type="influenced_by",
            description=description or f"Item {item_id} influenced decision {decision_id}",
        )

    def link_plan_dependencies(self, source_plan_id: str, dependent_plan_id: str) -> Link:
        """Link a plan that depends on another plan."""
        return self.create_link(
            source_id=source_plan_id,
            source_type="plan",
            target_id=dependent_plan_id,
            target_type="plan",
            link_type="depends_on",
            description=f"Plan {source_plan_id} depends on plan {dependent_plan_id}",
        )

    def get_incoming_links(self, object_id: str) -> List[Link]:
        """Get all links where the object is the target."""
        incoming = []
        for source_id, links_list in self.links.items():
            for link in links_list:
                if link.target_id == object_id:
                    incoming.append(link)
        return incoming

    def get_outgoing_links(self, object_id: str) -> List[Link]:
        """Get all links where the object is the source."""
        return self.links.get(object_id, [])

    def get_all_related(self, object_id: str) -> Dict[str, List[Link]]:
        """Get all related objects (both incoming and outgoing links)."""
        return {
            "incoming": self.get_incoming_links(object_id),
            "outgoing": self.get_outgoing_links(object_id),
        }

    def get_impact_chain(self, object_id: str, max_depth: int = 5) -> Dict[str, List[Dict]]:
        """
        Get the impact chain - all objects affected by changes to this object.

        Args:
            object_id: The object to trace impacts for
            max_depth: Maximum depth to traverse

        Returns:
            Dictionary showing dependent objects at each level
        """
        impact_chain = {"level_0": [{"id": object_id, "type": "unknown"}]}
        visited: Set[str] = {object_id}

        current_level = [object_id]

        for level in range(1, max_depth + 1):
            next_level = []
            level_objects = []

            for obj_id in current_level:
                # Find all objects that depend on this one
                incoming = self.get_incoming_links(obj_id)
                for link in incoming:
                    if link.source_id not in visited:
                        visited.add(link.source_id)
                        next_level.append(link.source_id)
                        level_objects.append({
                            "id": link.source_id,
                            "type": link.source_type,
                            "link_type": link.link_type,
                            "description": link.description,
                        })

            if level_objects:
                impact_chain[f"level_{level}"] = level_objects

            if not next_level:
                break

            current_level = next_level

        return impact_chain

    def generate_traceability_report(self, object_id: str) -> str:
        """Generate a traceability report for an object."""
        related = self.get_all_related(object_id)
        impact_chain = self.get_impact_chain(object_id)

        lines = [
            f"# Traceability Report for {object_id}",
            "",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        # Outgoing links (what this object connects to)
        if related["outgoing"]:
            lines.extend([
                "## Outgoing Links (This object connects to)",
                ""
            ])
            for link in related["outgoing"]:
                lines.append(link.to_markdown_line())
            lines.append("")

        # Incoming links (what connects to this object)
        if related["incoming"]:
            lines.extend([
                "## Incoming Links (Objects that reference this)",
                ""
            ])
            for link in related["incoming"]:
                lines.append(link.to_markdown_line())
            lines.append("")

        # Impact chain
        if len(impact_chain) > 1:
            lines.extend([
                "## Impact Chain",
                "",
                "Objects that would be affected by changes to this object:",
                ""
            ])

            for level in sorted(impact_chain.keys(), key=lambda x: int(x.split("_")[1])):
                objects = impact_chain[level]
                if objects:
                    depth = int(level.split("_")[1])
                    indent = "  " * depth
                    for obj in objects:
                        lines.append(f"{indent}- {obj['type']}:{obj['id']}")
                        if "description" in obj and obj["description"]:
                            lines.append(f"{indent}  ({obj['description']})")

            lines.append("")

        return "\n".join(lines)

    def save_traceability_report(self, object_id: str) -> str:
        """Save traceability report to disk."""
        report = self.generate_traceability_report(object_id)

        report_path = self.links_dir / f"traceability_{object_id}.md"
        report_path.write_text(report, encoding='utf-8')

        return str(report_path)

    def generate_link_graph(self) -> Dict[str, List[Dict]]:
        """Generate a graph of all links for visualization."""
        nodes = set()
        edges = []

        for source_id, links_list in self.links.items():
            nodes.add((source_id, "unknown"))  # We don't track type globally, but could

            for link in links_list:
                nodes.add((link.target_id, link.target_type))
                edges.append({
                    "source": link.source_id,
                    "target": link.target_id,
                    "type": link.link_type,
                    "label": link.description,
                })

        return {
            "nodes": [{"id": node[0], "type": node[1]} for node in nodes],
            "edges": edges,
        }

    def get_link_statistics(self) -> Dict[str, any]:
        """Get statistics about all links."""
        all_links = []
        for links_list in self.links.values():
            all_links.extend(links_list)

        link_types = {}
        for link in all_links:
            link_types[link.link_type] = link_types.get(link.link_type, 0) + 1

        source_types = {}
        for link in all_links:
            source_types[link.source_type] = source_types.get(link.source_type, 0) + 1

        target_types = {}
        for link in all_links:
            target_types[link.target_type] = target_types.get(link.target_type, 0) + 1

        return {
            "total_links": len(all_links),
            "total_objects_with_links": len(self.links),
            "by_link_type": link_types,
            "by_source_type": source_types,
            "by_target_type": target_types,
        }

    def _persist_link(self, link: Link):
        """Save link to disk."""
        # Append to JSONL file
        jsonl_path = self.links_dir / "links.jsonl"

        existing_content = jsonl_path.read_text(encoding='utf-8') if jsonl_path.exists() else ""
        jsonl_path.write_text(
            existing_content + json.dumps(link.to_dict(), default=str) + "\n",
            encoding='utf-8'
        )

    def _load_existing_links(self):
        """Load existing links from disk."""
        jsonl_path = self.links_dir / "links.jsonl"

        if not jsonl_path.exists():
            return

        try:
            with open(jsonl_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        data = json.loads(line)
                        link = Link(
                            source_id=data['source_id'],
                            source_type=data['source_type'],
                            target_id=data['target_id'],
                            target_type=data['target_type'],
                            link_type=data['link_type'],
                            description=data['description'],
                            created_at=data['created_at'],
                            metadata=data.get('metadata', {}),
                        )

                        if link.source_id not in self.links:
                            self.links[link.source_id] = []

                        self.links[link.source_id].append(link)
        except Exception as e:
            print(f"Error loading traceability links: {e}")
