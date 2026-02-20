from pathlib import Path
from typing import List
from datetime import datetime
from .models import Item, ItemStatus

class VaultManager:
    def __init__(self, root: Path):
        self.root = root

    def list_items(self, dir_name: str) -> List[Item]:
        dir_path = self.root / dir_name
        items = []
        if dir_path.exists():
            for f in dir_path.iterdir():
                if f.suffix == ".md":
                    content = f.read_text()
                    # Create an Item with proper status based on directory
                    status_map = {
                        "Inbox": ItemStatus.INBOX,
                        "Needs_Action": ItemStatus.NEEDS_ACTION,
                        "Done": ItemStatus.DONE,
                        "Plans": ItemStatus.ARCHIVED,  # Plans are archived items
                        "Approvals": ItemStatus.APPROVAL_PENDING
                    }
                    status = status_map.get(dir_name, ItemStatus.INBOX)

                    items.append(Item(
                        id=f.stem,
                        content=content,
                        status=status,
                        created_at=datetime.fromtimestamp(f.stat().st_ctime),
                        updated_at=datetime.fromtimestamp(f.stat().st_mtime)
                    ))

        return items

    def move_item(self, src_dir: str, dst_dir: str, item_id: str):
        src = self.root / src_dir / f"{item_id}.md"
        dst = self.root / dst_dir / f"{item_id}.md"
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            src.rename(dst)