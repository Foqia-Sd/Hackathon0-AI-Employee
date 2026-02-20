"""
Silver-tier Functional AI Assistant
"""

from .models import Item, Plan, ApprovalRequest, UserAction
from .vault_manager import VaultManager
from .cli import cli

__all__ = ['Item', 'Plan', 'ApprovalRequest', 'UserAction', 'VaultManager', 'cli']