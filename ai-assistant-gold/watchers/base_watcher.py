"""
Generic watcher base class for the Silver-tier Functional AI Assistant
"""

import abc
import sys
import time
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from models import Item
from vault_manager import VaultManager


@dataclass
class WatchResult:
    """Result of a watch operation."""
    success: bool
    items: List[Item]
    message: str = ""
    metadata: Dict[str, Any] = None


class BaseWatcher(abc.ABC):
    """
    Abstract base class for watcher implementations.

    Provides common functionality for monitoring external services
    and processing the received information.
    """

    def __init__(self, name: str, vault_manager: VaultManager, config: Dict[str, Any]):
        self.name = name
        self.vault_manager = vault_manager
        self.config = config
        self.is_running = False
        self.last_poll_time = None
        self.poll_interval = config.get('poll_interval', 30)  # seconds
        self.daemon_thread = None

        # Callback for when new items are detected
        self.on_new_items_callback: Optional[Callable[[List[Item]], None]] = None

    def start_watching(self, daemon: bool = True):
        """
        Start watching for new information.

        Args:
            daemon: Whether to run the watcher as a daemon thread
        """
        if self.is_running:
            return

        self.is_running = True
        if daemon:
            self.daemon_thread = threading.Thread(target=self._polling_loop, daemon=True)
            self.daemon_thread.start()
        else:
            self._polling_loop()

    def stop_watching(self):
        """Stop watching for new information."""
        self.is_running = False
        if self.daemon_thread and self.daemon_thread.is_alive():
            self.daemon_thread.join(timeout=5)  # Wait up to 5 seconds for graceful shutdown

    def _polling_loop(self):
        """Internal polling loop that runs continuously."""
        while self.is_running:
            try:
                result = self.watch_once()

                if result.success and result.items:
                    self._process_new_items(result.items)

                # Sleep for the polling interval
                time.sleep(self.poll_interval)

            except Exception as e:
                print(f"Error in {self.name} watcher: {str(e)}")
                time.sleep(self.poll_interval)  # Still sleep to prevent tight error loops

    def watch_once(self) -> WatchResult:
        """
        Perform a single watch operation.

        Returns:
            WatchResult containing success status, items found, and metadata
        """
        self.last_poll_time = datetime.now()
        return self._perform_watch()

    @abc.abstractmethod
    def _perform_watch(self) -> WatchResult:
        """
        Abstract method to perform the actual watch operation.
        Must be implemented by subclasses.

        Returns:
            WatchResult containing success status, items found, and metadata
        """
        pass

    def _process_new_items(self, items: List[Item]):
        """
        Process newly detected items.

        Args:
            items: List of new items to process
        """
        for item in items:
            # Save the item to the vault
            self.vault_manager.save_item(item, 'inbox')

            print(f"[{self.name}] Added new item to inbox: {item.id}")

        # Call the callback if registered
        if self.on_new_items_callback:
            self.on_new_items_callback(items)

    def register_new_items_callback(self, callback: Callable[[List[Item]], None]):
        """
        Register a callback to be called when new items are detected.

        Args:
            callback: Function to call with the list of new items
        """
        self.on_new_items_callback = callback

    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the watcher.

        Returns:
            Dictionary with status information
        """
        return {
            'name': self.name,
            'is_running': self.is_running,
            'last_poll_time': self.last_poll_time,
            'poll_interval': self.poll_interval,
            'config_keys': list(self.config.keys())
        }


# Example usage and testing
if __name__ == "__main__":
    from ..vault_manager import VaultManager

    # Create a mock vault manager for testing
    vault_path = Path("./vault")
    vault_mgr = VaultManager(vault_path)

    # Example of how to extend the base class
    class MockWatcher(BaseWatcher):
        def _perform_watch(self) -> WatchResult:
            # This would normally connect to an external service
            # For demo purposes, we'll just return a mock result
            from ..models import Item

            # Create a mock item occasionally
            import random
            if random.random() < 0.3:  # 30% chance of creating an item
                item = Item(
                    content="Mock item from watcher",
                    source=self.name
                )
                return WatchResult(success=True, items=[item], message="Mock item created")

            return WatchResult(success=True, items=[], message="No new items")

    # Test the mock watcher
    config = {'poll_interval': 5}  # Poll every 5 seconds for testing
    watcher = MockWatcher("MockWatcher", vault_mgr, config)

    def on_new_items(items):
        print(f"Callback: Received {len(items)} new items")

    watcher.register_new_items_callback(on_new_items)

    print("Starting mock watcher (will run for 20 seconds)...")
    watcher.start_watching(daemon=True)

    # Let it run for a while
    time.sleep(20)

    watcher.stop_watching()
    print("Watcher stopped.")