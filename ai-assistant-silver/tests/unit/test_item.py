"""
Unit tests for the Item data model
"""

import pytest
from datetime import datetime
from uuid import uuid4
from src.ai_assistant_silver.models.item import Item, ItemStatus, CategoryType


class TestItemCreation:
    """Test Item model creation and validation"""

    def test_create_item_with_required_fields(self):
        """Test creating an item with only required fields"""
        item = Item(content="Test item content")

        assert item.content == "Test item content"
        assert item.status == ItemStatus.INBOX
        assert item.category is None
        assert item.priority == 1
        assert item.tags == []
        assert item.metadata == {}

    def test_create_item_with_all_fields(self):
        """Test creating an item with all fields"""
        now = datetime.now()
        item = Item(
            content="Complete item",
            status=ItemStatus.NEEDS_ACTION,
            category=CategoryType.BUSINESS,
            priority=3,
            source="gmail",
            tags=["urgent", "follow-up"],
            metadata={"sender": "john@example.com"}
        )

        assert item.content == "Complete item"
        assert item.status == ItemStatus.NEEDS_ACTION
        assert item.category == CategoryType.BUSINESS
        assert item.priority == 3
        assert item.source == "gmail"
        assert item.tags == ["urgent", "follow-up"]
        assert item.metadata == {"sender": "john@example.com"}

    def test_item_id_is_unique(self):
        """Test that each item gets a unique ID"""
        item1 = Item(content="Item 1")
        item2 = Item(content="Item 2")

        assert item1.id != item2.id

    def test_item_id_is_valid_uuid(self):
        """Test that item ID is a valid UUID"""
        item = Item(content="Test content")

        from uuid import UUID
        # Should not raise an exception
        UUID(item.id)


class TestItemValidation:
    """Test Item model validation rules"""

    def test_content_cannot_be_empty(self):
        """Test that content cannot be empty"""
        with pytest.raises(ValueError):
            Item(content="")

    def test_content_cannot_be_whitespace_only(self):
        """Test that content cannot be whitespace only"""
        with pytest.raises(ValueError):
            Item(content="   ")

    def test_content_must_be_between_1_and_10000_chars(self):
        """Test content length constraints"""
        # Valid content
        item = Item(content="x" * 10000)
        assert len(item.content) == 10000

        # Invalid - too long
        with pytest.raises(ValueError):
            Item(content="x" * 10001)

    def test_priority_must_be_between_1_and_5(self):
        """Test priority constraints"""
        # Valid priorities
        for priority in [1, 2, 3, 4, 5]:
            item = Item(content="Test", priority=priority)
            assert item.priority == priority

        # Invalid priorities
        with pytest.raises(ValueError):
            Item(content="Test", priority=0)

        with pytest.raises(ValueError):
            Item(content="Test", priority=6)

    def test_status_enum_validation(self):
        """Test that status must be a valid ItemStatus"""
        item = Item(content="Test", status=ItemStatus.DONE)
        assert item.status == ItemStatus.DONE

        # Invalid status should be caught by pydantic
        with pytest.raises(ValueError):
            Item(content="Test", status="invalid_status")

    def test_category_enum_validation(self):
        """Test that category must be a valid CategoryType or None"""
        item = Item(content="Test", category=CategoryType.PERSONAL)
        assert item.category == CategoryType.PERSONAL

        with pytest.raises(ValueError):
            Item(content="Test", category="invalid_category")


class TestItemMethods:
    """Test Item methods"""

    def test_mark_processed(self):
        """Test marking an item as processed"""
        item = Item(content="Test")
        assert item.processed_at is None

        item.mark_processed()

        assert item.processed_at is not None
        assert item.updated_at is not None

    def test_mark_processed_updates_timestamps(self):
        """Test that mark_processed updates both timestamps"""
        item = Item(content="Test")
        original_updated_at = item.updated_at

        # Small delay to ensure timestamp difference
        import time
        time.sleep(0.01)

        item.mark_processed()

        assert item.processed_at > original_updated_at
        assert item.updated_at > original_updated_at

    def test_update_status(self):
        """Test updating item status"""
        item = Item(content="Test", status=ItemStatus.INBOX)
        assert item.status == ItemStatus.INBOX

        item.update_status(ItemStatus.NEEDS_ACTION)
        assert item.status == ItemStatus.NEEDS_ACTION

        item.update_status(ItemStatus.DONE)
        assert item.status == ItemStatus.DONE

    def test_update_status_updates_timestamp(self):
        """Test that update_status updates the timestamp"""
        item = Item(content="Test")
        original_updated_at = item.updated_at

        import time
        time.sleep(0.01)

        item.update_status(ItemStatus.PROCESSING)

        assert item.updated_at > original_updated_at


class TestItemRelationships:
    """Test item relationships and metadata"""

    def test_related_items(self):
        """Test managing related items"""
        item1 = Item(content="Item 1")
        item2_id = str(uuid4())

        item1.related_items.append(item2_id)

        assert item2_id in item1.related_items
        assert len(item1.related_items) == 1

    def test_parent_item(self):
        """Test parent-child relationships"""
        parent_id = str(uuid4())
        item = Item(content="Sub-item", parent_item=parent_id)

        assert item.parent_item == parent_id

    def test_tags(self):
        """Test tags management"""
        item = Item(
            content="Tagged item",
            tags=["important", "urgent", "review"]
        )

        assert len(item.tags) == 3
        assert "important" in item.tags
        assert "urgent" in item.tags

    def test_metadata(self):
        """Test metadata management"""
        metadata = {
            "source_email": "john@example.com",
            "thread_id": "12345",
            "importance": "high"
        }
        item = Item(content="Item with metadata", metadata=metadata)

        assert item.metadata == metadata
        assert item.metadata["source_email"] == "john@example.com"


class TestItemEnums:
    """Test ItemStatus and CategoryType enums"""

    def test_item_status_enum_values(self):
        """Test all ItemStatus enum values"""
        assert ItemStatus.INBOX.value == "inbox"
        assert ItemStatus.NEEDS_ACTION.value == "needs_action"
        assert ItemStatus.PROCESSING.value == "processing"
        assert ItemStatus.APPROVAL_PENDING.value == "approval_pending"
        assert ItemStatus.DONE.value == "done"
        assert ItemStatus.ARCHIVED.value == "archived"

    def test_category_type_enum_values(self):
        """Test all CategoryType enum values"""
        assert CategoryType.EMAIL.value == "email"
        assert CategoryType.BUSINESS.value == "business"
        assert CategoryType.STUDY.value == "study"
        assert CategoryType.PERSONAL.value == "personal"

    def test_all_item_statuses_usable(self):
        """Test that all item statuses can be used"""
        for status in ItemStatus:
            item = Item(content="Test", status=status)
            assert item.status == status

    def test_all_categories_usable(self):
        """Test that all categories can be used"""
        for category in CategoryType:
            item = Item(content="Test", category=category)
            assert item.category == category
