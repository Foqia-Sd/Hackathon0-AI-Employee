"""
Vault Manager for Gold-tier AI Assistant
Simplified version for watcher compatibility
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional

# Support running from root directory
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from models import Item


class VaultManager:
    """Simple vault file manager for Gold-tier AI Assistant"""

    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.inbox_dir = vault_path / "Inbox"
        self.needs_action_dir = vault_path / "Needs_Action"
        self.done_dir = vault_path / "Done"
        self.plans_dir = vault_path / "Plans"
        self.approvals_dir = vault_path / "Approvals"

    def ensure_dirs(self):
        """Ensure all vault directories exist"""
        for d in [self.inbox_dir, self.needs_action_dir, self.done_dir, self.plans_dir, self.approvals_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def save_item(self, item: Item, folder: str = "inbox") -> Path:
        """Save an item to the vault"""
        self.ensure_dirs()
        
        # Determine target directory
        if folder == "inbox":
            target_dir = self.inbox_dir
        elif folder == "needs_action":
            target_dir = self.needs_action_dir
        elif folder == "done":
            target_dir = self.done_dir
        else:
            target_dir = self.inbox_dir

        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        source = item.source.replace(":", "_").replace("/", "_")
        filename = f"{source}_{timestamp}.md"
        filepath = target_dir / filename

        # Write item content
        content = f"# Item from {item.source}\n\n"
        content += f"**Created**: {datetime.now().isoformat()}\n"
        content += f"**Tags**: {', '.join(item.tags)}\n\n"
        content += "---\n\n"
        content += item.content

        if item.metadata:
            content += "\n\n---\n\n## Metadata\n\n"
            for key, value in item.metadata.items():
                content += f"- **{key}**: {value}\n"

        filepath.write_text(content, encoding='utf-8')
        return filepath

    def get_inbox_items(self) -> List[Path]:
        """Get all items in Inbox"""
        if not self.inbox_dir.exists():
            return []
        return list(self.inbox_dir.glob("*"))

    def get_approval_status(self, item_name: str) -> Optional[str]:
        """Check if item has approval"""
        approval_file = self.approvals_dir / f"{item_name}.approval"
        if approval_file.exists():
            return approval_file.read_text().strip()
        return None

    def move_item(self, item_path: Path, target_dir: Path) -> bool:
        """Move item to target directory"""
        try:
            target_path = target_dir / item_path.name
            item_path.rename(target_path)
            return True
        except Exception:
            return False


__all__ = ['VaultManager']
