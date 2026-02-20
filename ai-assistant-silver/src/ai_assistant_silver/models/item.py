"""
Item data model with validation rules for the Silver-tier Functional AI Assistant
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, validator
import uuid


class ItemStatus(str, Enum):
    INBOX = "inbox"
    NEEDS_ACTION = "needs_action"
    PROCESSING = "processing"
    APPROVAL_PENDING = "approval_pending"
    DONE = "done"
    ARCHIVED = "archived"


class CategoryType(str, Enum):
    EMAIL = "email"
    BUSINESS = "business"
    STUDY = "study"
    PERSONAL = "personal"


class Item(BaseModel):
    """
    Represents an item in the AI assistant vault system.

    Each item represents a task, request, or piece of information that needs
    to be processed by the AI assistant system.
    """
    # Unique identifier for the item
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier for the item")

    # Content of the item
    content: str = Field(..., min_length=1, max_length=10000, description="Main content of the item")

    # Status tracking
    status: ItemStatus = Field(default=ItemStatus.INBOX, description="Current status of the item")

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.now, description="When the item was created")
    updated_at: datetime = Field(default_factory=datetime.now, description="When the item was last updated")
    processed_at: Optional[datetime] = Field(None, description="When the item was processed")

    # Classification
    category: Optional[CategoryType] = Field(None, description="Category of the item")
    priority: int = Field(default=1, ge=1, le=5, description="Priority level (1-5, higher is more urgent)")

    # Metadata
    source: Optional[str] = Field(None, description="Source of the item (e.g., gmail, linkedin, manual)")
    tags: List[str] = Field(default=[], description="Tags for categorization and search")
    metadata: Dict[str, str] = Field(default={}, description="Additional metadata")

    # Relationships
    related_items: List[str] = Field(default=[], description="IDs of related items")
    parent_item: Optional[str] = Field(None, description="ID of parent item if this is a sub-item")

    # Validation rules
    @validator('content')
    def validate_content(cls, v):
        if not v.strip():
            raise ValueError('Content cannot be empty or whitespace only')
        return v

    @validator('id')
    def validate_id_format(cls, v):
        # Basic UUID format validation
        try:
            uuid.UUID(v)
        except ValueError:
            raise ValueError('ID must be a valid UUID')
        return v

    def mark_processed(self):
        """Mark the item as processed and update the timestamp."""
        self.processed_at = datetime.now()
        self.updated_at = datetime.now()

    def update_status(self, new_status: ItemStatus):
        """Update the status and update timestamp."""
        self.status = new_status
        self.updated_at = datetime.now()


# Example usage:
if __name__ == "__main__":
    # Create a sample item
    sample_item = Item(
        content="Send follow-up email to John regarding the proposal",
        category=CategoryType.EMAIL,
        priority=3,
        tags=["follow-up", "proposal"],
        source="manual"
    )
    print(f"Created item: {sample_item.id}")
    print(f"Content: {sample_item.content}")
    print(f"Status: {sample_item.status}")
    print(f"Priority: {sample_item.priority}")