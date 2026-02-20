"""
Item processor to move files between vault directories for the Silver-tier Functional AI Assistant
"""

import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from .models import Item, ItemStatus, CategoryType
from .vault_manager import VaultManager


class ItemProcessorError(Exception):
    """Custom exception for item processing operations."""
    pass


class ItemProcessor:
    """
    Processes items by moving them between vault directories based on rules and criteria.
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault_manager = vault_manager
        self.classification_rules = self._load_classification_rules()

    def _load_classification_rules(self) -> Dict[str, str]:
        """
        Load classification rules for categorizing items.

        Returns:
            Dictionary mapping patterns to categories
        """
        return {
            r'(?i)\b(email|reply|response|message|contact|reach out|follow up)\b': CategoryType.EMAIL,
            r'(?i)\b(meeting|appointment|schedule|calendar|call|zoom|teams)\b': CategoryType.BUSINESS,
            r'(?i)\b(study|learn|course|education|training|certificate|degree)\b': CategoryType.STUDY,
            r'(?i)\b(personal|family|health|vacation|holiday|birthday)\b': CategoryType.PERSONAL,
            r'(?i)\b(contract|agreement|proposal|quote|offer|deal)\b': CategoryType.BUSINESS,
            r'(?i)\b(post|social media|linkedin|twitter|facebook)\b': CategoryType.BUSINESS,
        }

    def process_inbox(self) -> Dict[str, int]:
        """
        Process all items in the Inbox directory.

        Returns:
            Dictionary with counts of items moved to each directory
        """
        inbox_items = self.vault_manager.list_items('inbox')
        moved_counts = {'needs_action': 0, 'done': 0, 'approvals': 0}

        for item in inbox_items:
            try:
                target_dir = self._determine_target_directory(item)
                if target_dir != 'inbox':
                    success = self.vault_manager.move_item(item.id, 'inbox', target_dir)
                    if success:
                        moved_counts[target_dir] = moved_counts.get(target_dir, 0) + 1
                        print(f"Moved item {item.id} to {target_dir}")
            except Exception as e:
                print(f"Error processing item {item.id}: {str(e)}")

        return moved_counts

    def _determine_target_directory(self, item: Item) -> str:
        """
        Determine the target directory for an item based on its properties.

        Args:
            item: The item to classify

        Returns:
            Target directory name
        """
        # If item already has a category, use it to determine the target
        if item.category:
            if item.category in [CategoryType.EMAIL, CategoryType.BUSINESS]:
                return 'needs_action'
            elif item.category in [CategoryType.STUDY, CategoryType.PERSONAL]:
                return 'needs_action'

        # Use content-based classification
        category = self._classify_content(item.content)
        if category:
            item.category = category
            # Update the item in the vault with the new classification
            self.vault_manager.save_item(item, 'inbox')  # Save back to update metadata

        # Apply priority and status rules
        if item.priority >= 4:
            return 'needs_action'

        # Default to needs_action for most items, done for simple acknowledgments
        if self._is_simple_acknowledgment(item.content):
            return 'done'
        else:
            return 'needs_action'

    def _classify_content(self, content: str) -> Optional[CategoryType]:
        """
        Classify content based on patterns.

        Args:
            content: Content to classify

        Returns:
            CategoryType if matched, None otherwise
        """
        for pattern, category in self.classification_rules.items():
            if re.search(pattern, content):
                return category
        return None

    def _is_simple_acknowledgment(self, content: str) -> bool:
        """
        Check if content is a simple acknowledgment that can be marked as done.

        Args:
            content: Content to check

        Returns:
            True if it's a simple acknowledgment, False otherwise
        """
        acknowledgment_patterns = [
            r'(?i)\b(thanks|thank you|acknowledged|got it|understood|noted|received)\b',
        ]

        for pattern in acknowledgment_patterns:
            if re.search(pattern, content):
                # Make sure it's not a complex request disguised as thanks
                if not re.search(r'(?i)\b(do|please|need|help|send|make|create|update|change|fix)\b', content):
                    return True
        return False

    def process_item_by_id(self, item_id: str, source_dir: str = 'inbox') -> str:
        """
        Process a specific item by ID.

        Args:
            item_id: ID of the item to process
            source_dir: Source directory of the item

        Returns:
            Target directory name
        """
        item = self.vault_manager.load_item(item_id, source_dir)
        if not item:
            raise ItemProcessorError(f"Item {item_id} not found in {source_dir}")

        target_dir = self._determine_target_directory(item)

        if target_dir != source_dir:
            success = self.vault_manager.move_item(item_id, source_dir, target_dir)
            if not success:
                raise ItemProcessorError(f"Failed to move item {item_id} from {source_dir} to {target_dir}")

        return target_dir

    def move_item_to_directory(self, item_id: str, source_dir: str, dest_dir: str) -> bool:
        """
        Move an item from source directory to destination directory.

        Args:
            item_id: ID of the item to move
            source_dir: Source directory
            dest_dir: Destination directory

        Returns:
            True if successful, False otherwise
        """
        return self.vault_manager.move_item(item_id, source_dir, dest_dir)

    def process_items_by_criteria(self, source_dir: str, target_dir: str, criteria_func) -> int:
        """
        Process items from source directory to target directory based on criteria.

        Args:
            source_dir: Source directory to process
            target_dir: Target directory for items meeting criteria
            criteria_func: Function that takes an Item and returns True if it should be moved

        Returns:
            Number of items moved
        """
        items = self.vault_manager.list_items(source_dir)
        moved_count = 0

        for item in items:
            if criteria_func(item):
                success = self.vault_manager.move_item(item.id, source_dir, target_dir)
                if success:
                    moved_count += 1
                    print(f"Moved item {item.id} to {target_dir} based on criteria")

        return moved_count

    def bulk_process(self, rules: List[Tuple[str, str, callable]]) -> Dict[str, int]:
        """
        Perform bulk processing based on multiple rules.

        Args:
            rules: List of tuples (source_dir, target_dir, criteria_func)

        Returns:
            Dictionary with counts of items moved for each rule
        """
        results = {}

        for source_dir, target_dir, criteria_func in rules:
            moved_count = self.process_items_by_criteria(source_dir, target_dir, criteria_func)
            results[f"{source_dir}_to_{target_dir}"] = moved_count

        return results

    def get_processing_statistics(self) -> Dict[str, any]:
        """
        Get statistics about item processing.

        Returns:
            Dictionary with processing statistics
        """
        stats = {}

        # Get counts by directory
        dir_counts = self.vault_manager.get_item_count_by_directory()
        stats['directory_counts'] = dir_counts

        # Processed items (items that have been moved from Inbox)
        inbox_items = self.vault_manager.list_items('inbox')
        needs_action_items = self.vault_manager.list_items('needs_action')
        done_items = self.vault_manager.list_items('done')

        stats['total_items'] = sum(dir_counts.values())
        stats['awaiting_processing'] = len(inbox_items)
        stats['needs_attention'] = len(needs_action_items)
        stats['completed'] = len(done_items)

        # Calculate processing rate (based on items moved from inbox)
        total_processed = stats['needs_attention'] + stats['completed']
        stats['processing_rate'] = (total_processed / stats['total_items']) * 100 if stats['total_items'] > 0 else 0

        return stats


# Example usage:
if __name__ == "__main__":
    from .vault_manager import VaultManager

    # Create a vault manager instance
    vault = VaultManager(Path("./vault"))

    # Create an item processor
    processor = ItemProcessor(vault)

    # Create a sample item and save it to the vault
    from .models import Item

    sample_items = [
        Item(content="Please send the quarterly report to the client", category=None, priority=3, source="email"),
        Item(content="Thanks for the meeting yesterday", category=None, priority=1, source="email"),
        Item(content="Need to schedule team meeting for next week", category=None, priority=4, source="calendar"),
        Item(content="Study for the certification exam", category=None, priority=2, source="personal"),
    ]

    # Save sample items to the inbox
    for item in sample_items:
        vault.save_item(item, 'inbox')
        print(f"Saved item {item.id} to inbox")

    # Process the inbox
    print("\nProcessing inbox...")
    moved_counts = processor.process_inbox()
    print(f"Items moved: {moved_counts}")

    # Get processing statistics
    stats = processor.get_processing_statistics()
    print(f"\nProcessing statistics: {stats}")