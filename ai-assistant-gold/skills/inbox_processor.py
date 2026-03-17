"""
Inbox processor skill for parsing incoming items for the Gold-tier AI Assistant
"""

import re
import sys
from typing import Dict, List, Tuple, Optional
from pathlib import Path

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from models import Item
from vault_manager import VaultManager

# CategoryType fallback
try:
    from src.ai_assistant_silver.models.item import CategoryType
except ImportError:
    CategoryType = str


class InboxProcessorError(Exception):
    """Custom exception for inbox processor operations."""
    pass


class InboxProcessor:
    """
    Processes incoming items from various sources and prepares them for the vault.
    Extracts content, enriches metadata, and formats output for storage.
    """

    def __init__(self, vault_manager: VaultManager):
        self.vault_manager = vault_manager
        self.content_extractors = {
            'email': self._extract_email_content,
            'linkedin': self._extract_linkedin_content,
            'generic': self._extract_generic_content
        }

    def process_raw_input(self, raw_data: Dict[str, any], source_type: str = 'generic') -> Item:
        """
        Process raw input data and convert it to an Item.

        Args:
            raw_data: Raw data from external source
            source_type: Type of source ('email', 'linkedin', 'generic')

        Returns:
            Processed Item ready for vault storage
        """
        # Extract content based on source type
        content, metadata = self.content_extractors.get(source_type, self._extract_generic_content)(raw_data)

        # Create an initial item
        item = Item(
            content=content,
            source=f"{source_type}:{raw_data.get('source_id', 'unknown')}",
            metadata=metadata
        )

        # Enrich the item with additional metadata
        item = self._enrich_item_metadata(item, raw_data)

        # Classify the item
        item = self._classify_item(item)

        return item

    def _extract_email_content(self, raw_data: Dict[str, any]) -> Tuple[str, Dict[str, any]]:
        """
        Extract content from raw email data.

        Args:
            raw_data: Raw email data

        Returns:
            Tuple of (content string, metadata dict)
        """
        subject = raw_data.get('subject', '')
        body = raw_data.get('body', '')
        sender = raw_data.get('sender', '')
        date = raw_data.get('date', '')

        # Combine subject and body for content
        content = f"From: {sender}\nDate: {date}\nSubject: {subject}\n\n{body}"

        metadata = {
            'email_sender': sender,
            'email_subject': subject,
            'email_date': date,
            'source_type': 'email',
            'original_size': len(content)
        }

        return content, metadata

    def _extract_linkedin_content(self, raw_data: Dict[str, any]) -> Tuple[str, Dict[str, any]]:
        """
        Extract content from raw LinkedIn data.

        Args:
            raw_data: Raw LinkedIn data

        Returns:
            Tuple of (content string, metadata dict)
        """
        title = raw_data.get('title', '')
        content_body = raw_data.get('content', '')
        author = raw_data.get('author', '')
        post_url = raw_data.get('url', '')
        date = raw_data.get('date', '')

        # Combine for content
        content = f"LinkedIn Post by: {author}\nDate: {date}\nTitle: {title}\nURL: {post_url}\n\n{content_body}"

        metadata = {
            'linkedin_author': author,
            'linkedin_title': title,
            'linkedin_url': post_url,
            'linkedin_date': date,
            'source_type': 'linkedin',
            'original_size': len(content)
        }

        return content, metadata

    def _extract_generic_content(self, raw_data: Dict[str, any]) -> Tuple[str, Dict[str, any]]:
        """
        Extract content from generic raw data.

        Args:
            raw_data: Raw data of unknown type

        Returns:
            Tuple of (content string, metadata dict)
        """
        content = str(raw_data.get('content', ''))
        title = raw_data.get('title', 'Untitled')
        source = raw_data.get('source', 'unknown')

        if not content:
            content = str(raw_data)

        content = f"{title}\n\n{content}"

        metadata = {
            'source_type': 'generic',
            'source': source,
            'original_size': len(content)
        }

        return content, metadata

    def _enrich_item_metadata(self, item: Item, raw_data: Dict[str, any]) -> Item:
        """
        Enrich the item with additional metadata extracted from raw data.

        Args:
            item: The item to enrich
            raw_data: Original raw data

        Returns:
            Enriched Item
        """
        # Extract potential tags from content
        tags = self._extract_tags_from_content(item.content)
        item.tags.extend(tags)

        # Determine priority based on content analysis
        item.priority = self._determine_priority(item.content)

        # Extract any references to other items or entities
        related_items = self._extract_related_entities(item.content)
        item.related_items.extend(related_items)

        return item

    def _extract_tags_from_content(self, content: str) -> List[str]:
        """
        Extract potential tags from content.

        Args:
            content: Content to analyze

        Returns:
            List of potential tags
        """
        tags = []

        # Look for hashtags
        hashtag_pattern = r'#(\w+)'
        hashtags = re.findall(hashtag_pattern, content, re.IGNORECASE)
        tags.extend([tag.lower() for tag in hashtags])

        # Look for specific terms that might indicate tags
        term_patterns = [
            r'\b(project|task|urgent|important|meeting|deadline)\b',
            r'\b(work|personal|home|family)\b',
            r'\b(\w+@\w+\.\w+)\b'  # email addresses as tags
        ]

        for pattern in term_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            tags.extend([match.lower() if isinstance(match, str) else match[0].lower() for match in matches])

        # Remove duplicates and return
        return list(set(tags))

    def _determine_priority(self, content: str) -> int:
        """
        Determine priority based on content analysis.

        Args:
            content: Content to analyze

        Returns:
            Priority level (1-5)
        """
        priority = 1  # Default low priority

        # Keywords that increase priority
        high_priority_keywords = [
            r'urgent', r'asap', r'immediately', r'critical', r'emergency',
            r'deadline', r'today', r'now', r'important', r'attention'
        ]

        content_lower = content.lower()

        for keyword in high_priority_keywords:
            if re.search(keyword, content_lower):
                priority = max(priority, 4)  # High priority
                break

        # Keywords that indicate medium priority
        medium_priority_keywords = [
            r'meeting', r'report', r'follow', r'up', r'contact', r'reach',
            r'proposal', r'presentation', r'document', r'review'
        ]

        for keyword in medium_priority_keywords:
            if re.search(keyword, content_lower):
                priority = max(priority, 3)  # Medium-high priority
                break

        return priority

    def _extract_related_entities(self, content: str) -> List[str]:
        """
        Extract related entities from content (e.g., item IDs, references).

        Args:
            content: Content to analyze

        Returns:
            List of related entity IDs
        """
        # Look for UUID-like patterns that might be item IDs
        uuid_pattern = r'\b[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}\b'
        item_ids = re.findall(uuid_pattern, content, re.IGNORECASE)

        return item_ids

    def _classify_item(self, item: Item) -> Item:
        """
        Classify the item based on its content.

        Args:
            item: The item to classify

        Returns:
            Classified Item with category set
        """
        content = item.content.lower()

        # Classification rules
        if any(word in content for word in ['email', 'reply', 'response', 'message', 'contact']):
            item.category = CategoryType.EMAIL
        elif any(word in content for word in ['business', 'work', 'company', 'client', 'project', 'meeting', 'contract', 'deal']):
            item.category = CategoryType.BUSINESS
        elif any(word in content for word in ['study', 'learn', 'course', 'education', 'training', 'certificate', 'degree', 'school']):
            item.category = CategoryType.STUDY
        elif any(word in content for word in ['personal', 'family', 'health', 'vacation', 'holiday', 'birthday', 'private']):
            item.category = CategoryType.PERSONAL
        else:
            # Default classification based on source
            if 'email' in item.source:
                item.category = CategoryType.EMAIL
            elif 'linkedin' in item.source:
                item.category = CategoryType.BUSINESS

        return item

    def batch_process(self, raw_inputs: List[Tuple[Dict[str, any], str]]) -> List[Item]:
        """
        Process multiple raw inputs in batch.

        Args:
            raw_inputs: List of tuples (raw_data, source_type)

        Returns:
            List of processed Items
        """
        processed_items = []

        for raw_data, source_type in raw_inputs:
            try:
                item = self.process_raw_input(raw_data, source_type)
                processed_items.append(item)
            except Exception as e:
                print(f"Error processing raw input: {str(e)}")
                continue  # Skip problematic items and continue with others

        return processed_items


# Example usage:
if __name__ == "__main__":
    from ..vault_manager import VaultManager

    # Create a vault manager instance
    vault = VaultManager(Path("./vault"))

    # Create an inbox processor
    processor = InboxProcessor(vault)

    # Example email data
    email_data = {
        'subject': 'Meeting tomorrow',
        'body': 'Hi, just confirming our meeting scheduled for tomorrow at 10 AM.',
        'sender': 'colleague@example.com',
        'date': '2026-01-20',
        'source_id': 'email_12345'
    }

    # Process the email
    item = processor.process_raw_input(email_data, 'email')
    print(f"Processed item: {item.id}")
    print(f"Content preview: {item.content[:100]}...")
    print(f"Category: {item.category}")
    print(f"Priority: {item.priority}")
    print(f"Tags: {item.tags}")