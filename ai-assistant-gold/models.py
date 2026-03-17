"""
Models for Gold-tier AI Assistant
Re-exported from src.ai_assistant_silver for compatibility
"""

import sys
from pathlib import Path

# Support running from root directory
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from src.ai_assistant_silver.models.item import Item, ItemStatus
except ImportError:
    # Fallback: define minimal Item class
    from dataclasses import dataclass
    from typing import Any, Dict, List, Optional
    from datetime import datetime
    
    @dataclass
    class Item:
        content: str
        source: str
        metadata: Dict[str, Any] = None
        tags: List[str] = None
        
        def __post_init__(self):
            if self.metadata is None:
                self.metadata = {}
            if self.tags is None:
                self.tags = []
    
    class ItemStatus:
        PENDING = "pending"
        PROCESSING = "processing"
        COMPLETED = "completed"
        FAILED = "failed"

__all__ = ['Item', 'ItemStatus']
