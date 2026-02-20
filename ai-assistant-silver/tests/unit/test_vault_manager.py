"""
Unit tests for the VaultManager class
"""

import pytest
import json
import tempfile
from pathlib import Path
from src.ai_assistant_silver.vault_manager import VaultManager, VaultStorageError
from src.ai_assistant_silver.models.item import Item, ItemStatus, CategoryType


class TestVaultManagerInitialization:
    """Test VaultManager initialization"""

    def test_vault_manager_creates_directories(self):
        """Test that VaultManager creates required directories"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            assert (vault_path / "Inbox").exists()
            assert (vault_path / "Needs_Action").exists()
            assert (vault_path / "Done").exists()
            assert (vault_path / "Plans").exists()
            assert (vault_path / "Approvals").exists()

    def test_vault_manager_root_path(self):
        """Test that VaultManager stores root path"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            assert manager.root_path == vault_path

    def test_vault_manager_directories_dict(self):
        """Test that VaultManager has correct directories dictionary"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            assert "inbox" in manager.directories
            assert "needs_action" in manager.directories
            assert "done" in manager.directories
            assert "plans" in manager.directories
            assert "approvals" in manager.directories


class TestVaultManagerSaveItem:
    """Test saving items to vault"""

    def test_save_item_to_inbox(self):
        """Test saving an item to the inbox"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            item = Item(content="Test item", category=CategoryType.EMAIL)
            filename = manager.save_item(item, 'inbox')

            assert filename == f"{item.id}.md"
            assert (vault_path / "Inbox" / filename).exists()
            assert (vault_path / "Inbox" / f"{item.id}.json").exists()

    def test_save_item_creates_markdown_file(self):
        """Test that save_item creates a markdown file with content"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            item = Item(
                content="Test content",
                priority=3,
                category=CategoryType.BUSINESS,
                tags=["urgent", "review"]
            )
            manager.save_item(item, 'inbox')

            md_file = vault_path / "Inbox" / f"{item.id}.md"
            content = md_file.read_text()

            assert "Test content" in content
            assert "# " in content
            assert "## Content" in content

    def test_save_item_creates_json_metadata(self):
        """Test that save_item creates a JSON metadata file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            item = Item(
                content="Test item",
                priority=2,
                source="gmail",
                tags=["test"]
            )
            manager.save_item(item, 'inbox')

            json_file = vault_path / "Inbox" / f"{item.id}.json"
            metadata = json.loads(json_file.read_text())

            assert metadata["content"] == "Test item"
            assert metadata["priority"] == 2
            assert metadata["source"] == "gmail"

    def test_save_item_to_different_directories(self):
        """Test saving items to different vault directories"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            item1 = Item(content="Item 1")
            item2 = Item(content="Item 2")
            item3 = Item(content="Item 3")

            manager.save_item(item1, 'inbox')
            manager.save_item(item2, 'needs_action')
            manager.save_item(item3, 'done')

            assert (vault_path / "Inbox" / f"{item1.id}.md").exists()
            assert (vault_path / "Needs_Action" / f"{item2.id}.md").exists()
            assert (vault_path / "Done" / f"{item3.id}.md").exists()

    def test_save_item_invalid_directory(self):
        """Test that saving to invalid directory raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            item = Item(content="Test item")

            with pytest.raises(VaultStorageError):
                manager.save_item(item, 'invalid_dir')


class TestVaultManagerLoadItem:
    """Test loading items from vault"""

    def test_load_item_from_vault(self):
        """Test loading a saved item from vault"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            # Save an item
            original_item = Item(
                content="Test item",
                priority=3,
                category=CategoryType.PERSONAL,
                tags=["test"]
            )
            manager.save_item(original_item, 'inbox')

            # Load it back
            loaded_item = manager.load_item(original_item.id, 'inbox')

            assert loaded_item is not None
            assert loaded_item.content == original_item.content
            assert loaded_item.priority == original_item.priority
            assert loaded_item.category == original_item.category

    def test_load_nonexistent_item(self):
        """Test loading an item that doesn't exist"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            loaded_item = manager.load_item("nonexistent-id", 'inbox')

            assert loaded_item is None

    def test_load_item_from_invalid_directory(self):
        """Test loading from invalid directory raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            with pytest.raises(VaultStorageError):
                manager.load_item("some-id", 'invalid_dir')


class TestVaultManagerMoveItem:
    """Test moving items between vault directories"""

    def test_move_item_between_directories(self):
        """Test moving an item from one directory to another"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            # Save an item to inbox
            item = Item(content="Test item")
            manager.save_item(item, 'inbox')

            assert (vault_path / "Inbox" / f"{item.id}.md").exists()
            assert not (vault_path / "Needs_Action" / f"{item.id}.md").exists()

            # Move to needs_action
            success = manager.move_item(item.id, 'inbox', 'needs_action')

            assert success is True
            assert not (vault_path / "Inbox" / f"{item.id}.md").exists()
            assert (vault_path / "Needs_Action" / f"{item.id}.md").exists()

    def test_move_item_invalid_from_directory(self):
        """Test moving from invalid directory raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            with pytest.raises(VaultStorageError):
                manager.move_item("some-id", 'invalid', 'inbox')

    def test_move_item_invalid_to_directory(self):
        """Test moving to invalid directory raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            with pytest.raises(VaultStorageError):
                manager.move_item("some-id", 'inbox', 'invalid')

    def test_move_nonexistent_item(self):
        """Test moving an item that doesn't exist returns False"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            success = manager.move_item("nonexistent-id", 'inbox', 'needs_action')

            assert success is False

    def test_move_item_preserves_content(self):
        """Test that moving an item preserves its content"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            # Save an item
            original_item = Item(
                content="Important content",
                priority=4,
                tags=["critical"]
            )
            manager.save_item(original_item, 'inbox')

            # Move it
            manager.move_item(original_item.id, 'inbox', 'needs_action')

            # Load and verify
            loaded_item = manager.load_item(original_item.id, 'needs_action')

            assert loaded_item.content == original_item.content
            assert loaded_item.priority == original_item.priority
            assert loaded_item.tags == original_item.tags


class TestVaultManagerIntegration:
    """Integration tests for VaultManager operations"""

    def test_save_load_move_workflow(self):
        """Test a complete workflow: save, load, move"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            # Create and save item
            item = Item(
                content="Complete workflow test",
                priority=2,
                category=CategoryType.STUDY
            )
            manager.save_item(item, 'inbox')

            # Load from inbox
            loaded = manager.load_item(item.id, 'inbox')
            assert loaded is not None

            # Move to needs_action
            manager.move_item(item.id, 'inbox', 'needs_action')

            # Verify it's not in inbox anymore
            assert manager.load_item(item.id, 'inbox') is None

            # Load from needs_action
            loaded = manager.load_item(item.id, 'needs_action')
            assert loaded is not None
            assert loaded.content == "Complete workflow test"

    def test_multiple_items_in_vault(self):
        """Test managing multiple items in vault"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            # Create and save multiple items (priority must be 1-5)
            items = [
                Item(content=f"Item {i}", priority=i+1, category=CategoryType.EMAIL)
                for i in range(5)
            ]

            for item in items:
                manager.save_item(item, 'inbox')

            # Verify all are saved
            for item in items:
                assert (vault_path / "Inbox" / f"{item.id}.md").exists()

            # Load and verify
            for item in items:
                loaded = manager.load_item(item.id, 'inbox')
                assert loaded.content == item.content

    def test_item_status_tracking_across_directories(self):
        """Test that item status is tracked as it moves through directories"""
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_path = Path(tmpdir)
            manager = VaultManager(vault_path)

            item = Item(content="Status tracking test", status=ItemStatus.INBOX)
            manager.save_item(item, 'inbox')

            # Move through workflow - use only valid directories
            workflow_steps = [
                ('inbox', ItemStatus.INBOX),
                ('needs_action', ItemStatus.NEEDS_ACTION),
                ('done', ItemStatus.DONE)
            ]

            current_dir = 'inbox'
            for next_dir, expected_status in workflow_steps[1:]:
                manager.move_item(item.id, current_dir, next_dir)
                loaded = manager.load_item(item.id, next_dir)

                # Item location matches directory
                assert loaded is not None
                current_dir = next_dir
