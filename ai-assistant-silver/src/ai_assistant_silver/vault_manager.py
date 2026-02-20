"""
Enhanced vault manager for directory operations and file-based storage
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from .models import Item, Plan, ApprovalRequest, UserAction, ItemStatus


class VaultStorageError(Exception):
    """Custom exception for vault storage operations."""
    pass


class VaultManager:
    """
    Enhanced vault manager class for advanced directory operations
    and file-based storage with JSON metadata.
    """

    def __init__(self, root_path: Path):
        self.root_path = root_path
        self.directories = {
            'inbox': self.root_path / 'Inbox',
            'needs_action': self.root_path / 'Needs_Action',
            'done': self.root_path / 'Done',
            'plans': self.root_path / 'Plans',
            'approvals': self.root_path / 'Approvals'
        }

        # Create all directories if they don't exist
        for dir_path in self.directories.values():
            dir_path.mkdir(parents=True, exist_ok=True)

    def save_item(self, item: Item, target_dir: str = 'inbox') -> str:
        """
        Save an item to the vault with JSON metadata.

        Args:
            item: The item to save
            target_dir: Target directory name ('inbox', 'needs_action', etc.)

        Returns:
            The filename of the saved item
        """
        if target_dir not in self.directories:
            raise VaultStorageError(f"Invalid directory: {target_dir}")

        # Save the main content as markdown
        content_filename = f"{item.id}.md"
        content_path = self.directories[target_dir] / content_filename

        # Create markdown content
        md_content = f"""# {item.id}

## Content
{item.content}

## Metadata
- Status: {item.status}
- Created: {item.created_at.isoformat()}
- Updated: {item.updated_at.isoformat()}
- Priority: {item.priority}
- Category: {item.category or 'None'}
- Source: {item.source or 'None'}

## Tags
{', '.join(item.tags) if item.tags else 'None'}

## Related Items
{', '.join(item.related_items) if item.related_items else 'None'}
"""

        content_path.write_text(md_content, encoding='utf-8')

        # Save metadata as JSON
        meta_filename = f"{item.id}.json"
        meta_path = self.directories[target_dir] / meta_filename

        # Convert the item to dict and save as JSON
        item_dict = item.dict()
        meta_path.write_text(json.dumps(item_dict, default=str, indent=2), encoding='utf-8')

        return content_filename

    def load_item(self, item_id: str, source_dir: str = 'inbox') -> Optional[Item]:
        """
        Load an item from the vault.

        Args:
            item_id: The ID of the item to load
            source_dir: Source directory name

        Returns:
            The loaded Item or None if not found
        """
        if source_dir not in self.directories:
            raise VaultStorageError(f"Invalid directory: {source_dir}")

        meta_path = self.directories[source_dir] / f"{item_id}.json"

        if not meta_path.exists():
            return None

        try:
            item_data = json.loads(meta_path.read_text(encoding='utf-8'))
            return Item(**item_data)
        except Exception as e:
            raise VaultStorageError(f"Failed to load item {item_id}: {str(e)}")

    def move_item(self, item_id: str, from_dir: str, to_dir: str) -> bool:
        """
        Move an item between vault directories.

        Args:
            item_id: The ID of the item to move
            from_dir: Source directory
            to_dir: Destination directory

        Returns:
            True if successful, False otherwise
        """
        if from_dir not in self.directories or to_dir not in self.directories:
            raise VaultStorageError(f"Invalid directory: {from_dir} or {to_dir}")

        # Define file paths
        from_content_path = self.directories[from_dir] / f"{item_id}.md"
        to_content_path = self.directories[to_dir] / f"{item_id}.md"

        from_meta_path = self.directories[from_dir] / f"{item_id}.json"
        to_meta_path = self.directories[to_dir] / f"{item_id}.json"

        # Check if files exist
        if not from_content_path.exists() or not from_meta_path.exists():
            return False

        try:
            # Move the files
            to_content_path.parent.mkdir(parents=True, exist_ok=True)
            from_content_path.rename(to_content_path)

            to_meta_path.parent.mkdir(parents=True, exist_ok=True)
            from_meta_path.rename(to_meta_path)

            # Update the item's status if needed
            item = self.load_item(item_id, to_dir)
            if item:
                # Update status based on directory
                status_map = {
                    'inbox': ItemStatus.INBOX,
                    'needs_action': ItemStatus.NEEDS_ACTION,
                    'done': ItemStatus.DONE,
                    'plans': ItemStatus.ARCHIVED,
                    'approvals': ItemStatus.APPROVAL_PENDING
                }

                if item.status != status_map.get(to_dir):
                    item.status = status_map.get(to_dir, item.status)
                    # Save the updated item
                    self.save_item(item, to_dir)

            return True
        except Exception as e:
            raise VaultStorageError(f"Failed to move item {item_id}: {str(e)}")

    def list_items(self, directory: str = 'inbox') -> List[Item]:
        """
        List all items in a specific directory.

        Args:
            directory: Directory name to list items from

        Returns:
            List of items in the directory
        """
        if directory not in self.directories:
            raise VaultStorageError(f"Invalid directory: {directory}")

        items = []
        dir_path = self.directories[directory]

        # Look for all JSON metadata files
        for meta_file in dir_path.glob("*.json"):
            item_id = meta_file.stem
            try:
                item = self.load_item(item_id, directory)
                if item:
                    items.append(item)
            except VaultStorageError:
                # Skip items that can't be loaded
                continue

        return items

    def get_item_count_by_directory(self) -> Dict[str, int]:
        """
        Get count of items in each directory.

        Returns:
            Dictionary mapping directory names to item counts
        """
        counts = {}
        for dir_name, dir_path in self.directories.items():
            # Count JSON files (metadata files)
            json_files = list(dir_path.glob("*.json"))
            counts[dir_name] = len(json_files)
        return counts

    def search_items(self, query: str, directory: Optional[str] = None) -> List[Item]:
        """
        Search for items containing the query string.

        Args:
            query: String to search for
            directory: Optional directory to search in (searches all if None)

        Returns:
            List of matching items
        """
        search_dirs = [directory] if directory else list(self.directories.keys())
        matches = []

        for dir_name in search_dirs:
            items = self.list_items(dir_name)
            for item in items:
                if query.lower() in item.content.lower() or query.lower() in item.id.lower():
                    matches.append(item)

        return matches

    def delete_item(self, item_id: str, from_dir: str) -> bool:
        """
        Delete an item from the vault.

        Args:
            item_id: The ID of the item to delete
            from_dir: Directory to delete from

        Returns:
            True if successful, False otherwise
        """
        if from_dir not in self.directories:
            raise VaultStorageError(f"Invalid directory: {from_dir}")

        content_path = self.directories[from_dir] / f"{item_id}.md"
        meta_path = self.directories[from_dir] / f"{item_id}.json"

        try:
            if content_path.exists():
                content_path.unlink()
            if meta_path.exists():
                meta_path.unlink()
            return True
        except Exception:
            return False


# Example usage:
if __name__ == "__main__":
    from .models import Item

    # Create a vault manager instance
    vault = VaultManager(Path("./vault"))

    # Create a sample item
    sample_item = Item(
        content="Follow up with John about the project proposal",
        category="email",
        priority=3,
        tags=["follow-up", "project"],
        source="gmail"
    )

    print(f"Created item: {sample_item.id}")
    print(f"Content: {sample_item.content}")

    # Save the item to the vault
    filename = vault.save_item(sample_item, 'inbox')
    print(f"Saved item to vault: {filename}")

    # List items in inbox
    inbox_items = vault.list_items('inbox')
    print(f"Inbox contains {len(inbox_items)} items")

    # Get counts by directory
    counts = vault.get_item_count_by_directory()
    print(f"Item counts by directory: {counts}")