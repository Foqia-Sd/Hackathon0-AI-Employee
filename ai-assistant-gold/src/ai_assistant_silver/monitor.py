"""
Vault directory monitoring with file change detection for the Silver-tier Functional AI Assistant
"""

import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List
from threading import Thread, Event
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from .models import Item
from .vault_manager import VaultManager


class VaultChangeHandler(FileSystemEventHandler):
    """
    Handles file system events in the vault directories.
    """

    def __init__(self, vault_manager: VaultManager, callback: Callable = None):
        super().__init__()
        self.vault_manager = vault_manager
        self.callback = callback

    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith(('.md', '.json')):
            print(f"New file detected: {event.src_path}")
            if self.callback:
                self.callback('created', event.src_path)

    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith(('.md', '.json')):
            print(f"File modified: {event.src_path}")
            if self.callback:
                self.callback('modified', event.src_path)

    def on_moved(self, event):
        if not event.is_directory and event.dest_path.endswith(('.md', '.json')):
            print(f"File moved: {event.src_path} -> {event.dest_path}")
            if self.callback:
                self.callback('moved', event.dest_path)

    def on_deleted(self, event):
        if not event.is_directory and event.src_path.endswith(('.md', '.json')):
            print(f"File deleted: {event.src_path}")
            if self.callback:
                self.callback('deleted', event.src_path)


class VaultMonitor:
    """
    Monitors vault directories for file changes and processes them accordingly.
    """

    def __init__(self, vault_path: Path, vault_manager: VaultManager):
        self.vault_path = vault_path
        self.vault_manager = vault_manager
        self.observer = Observer()
        self.handler = VaultChangeHandler(vault_manager, self._on_change)
        self.monitoring = False
        self.event_thread = None
        self.shutdown_event = Event()

        # Track file processing to avoid duplicate processing
        self.last_processed: Dict[str, float] = {}

    def start_monitoring(self, recursive: bool = True):
        """
        Start monitoring the vault directories.

        Args:
            recursive: Whether to monitor subdirectories recursively
        """
        if self.monitoring:
            print("Vault monitoring is already running.")
            return

        # Schedule the observer for the vault directory
        self.observer.schedule(
            self.handler,
            str(self.vault_path),
            recursive=recursive
        )

        # Start the observer
        self.observer.start()
        self.monitoring = True
        self.shutdown_event.clear()

        print(f"Started monitoring vault directory: {self.vault_path}")

        # Start a thread to handle events
        self.event_thread = Thread(target=self._event_loop, daemon=True)
        self.event_thread.start()

    def stop_monitoring(self):
        """
        Stop monitoring the vault directories.
        """
        if not self.monitoring:
            print("Vault monitoring is not running.")
            return

        self.shutdown_event.set()
        self.observer.stop()
        self.observer.join()
        self.monitoring = False

        print("Stopped monitoring vault directory.")

    def _on_change(self, event_type: str, file_path: str):
        """
        Callback for file system events.

        Args:
            event_type: Type of event ('created', 'modified', 'moved', 'deleted')
            file_path: Path of the affected file
        """
        file_path_obj = Path(file_path)
        file_key = str(file_path_obj.resolve())

        # Simple debouncing to avoid processing the same file multiple times
        current_time = time.time()
        if file_key in self.last_processed:
            if current_time - self.last_processed[file_key] < 1.0:  # 1 second debounce
                return

        self.last_processed[file_key] = current_time

        # Process the event
        if event_type == 'created':
            self._handle_file_created(file_path_obj)
        elif event_type == 'modified':
            self._handle_file_modified(file_path_obj)
        elif event_type == 'moved':
            self._handle_file_moved(file_path_obj)
        elif event_type == 'deleted':
            self._handle_file_deleted(file_path_obj)

    def _handle_file_created(self, file_path: Path):
        """
        Handle file creation events.

        Args:
            file_path: Path of the created file
        """
        if file_path.suffix == '.md':
            print(f"Processing new markdown file: {file_path.name}")
            # If it's a new markdown file in Inbox, create an Item for it
            if 'Inbox' in str(file_path):
                try:
                    content = file_path.read_text(encoding='utf-8')
                    # Create an item from the file
                    item = Item(
                        content=content,
                        source=f"file:{file_path.name}"
                    )
                    # Save the item to the vault with proper metadata
                    self.vault_manager.save_item(item, 'inbox')
                    print(f"Created item {item.id} from file {file_path.name}")
                except Exception as e:
                    print(f"Error processing new file {file_path}: {str(e)}")

    def _handle_file_modified(self, file_path: Path):
        """
        Handle file modification events.

        Args:
            file_path: Path of the modified file
        """
        if file_path.suffix == '.json':
            # This might be metadata modification, reload the item
            item_id = file_path.stem
            dir_name = file_path.parent.name

            try:
                # Reload and update the item
                item = self.vault_manager.load_item(item_id, dir_name)
                if item:
                    # Update the stored version
                    self.vault_manager.save_item(item, dir_name)
                    print(f"Updated item {item_id} from file modification")
            except Exception as e:
                print(f"Error processing modified file {file_path}: {str(e)}")

    def _handle_file_moved(self, file_path: Path):
        """
        Handle file move events.

        Args:
            file_path: Path of the moved file (destination)
        """
        # The file has been moved to this new location
        # Update the item's status based on the new directory
        item_id = file_path.stem
        new_dir = file_path.parent.name

        # Determine the source directory by looking for the item in other directories
        for dir_name in ['Inbox', 'Needs_Action', 'Done', 'Plans', 'Approvals']:
            if dir_name.lower() != new_dir.lower():
                item = self.vault_manager.load_item(item_id, dir_name)
                if item:
                    # Move the item to the new directory
                    self.vault_manager.move_item(item_id, dir_name, new_dir.lower())
                    print(f"Moved item {item_id} from {dir_name} to {new_dir}")
                    break

    def _handle_file_deleted(self, file_path: Path):
        """
        Handle file deletion events.

        Args:
            file_path: Path of the deleted file
        """
        print(f"File deleted: {file_path.name}. This may require cleanup in the vault system.")

    def _event_loop(self):
        """
        Internal event loop to handle shutdown gracefully.
        """
        try:
            while not self.shutdown_event.is_set():
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass
        finally:
            if self.observer.is_alive():
                self.observer.stop()

    def is_monitoring(self) -> bool:
        """
        Check if the vault is currently being monitored.

        Returns:
            True if monitoring is active, False otherwise
        """
        return self.monitoring


# Example usage and standalone runner
if __name__ == "__main__":
    vault_path = Path("./vault")

    # Create vault manager
    vault_mgr = VaultManager(vault_path)

    # Create monitor
    monitor = VaultMonitor(vault_path, vault_mgr)

    try:
        # Start monitoring
        monitor.start_monitoring()

        print("Vault monitoring started. Press Ctrl+C to stop.")

        # Keep the main thread alive
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nStopping vault monitoring...")
        monitor.stop_monitoring()
        print("Vault monitoring stopped.")