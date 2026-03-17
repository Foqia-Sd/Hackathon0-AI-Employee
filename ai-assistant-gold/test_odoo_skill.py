#!/usr/bin/env python3
"""Test Odoo Skill directly"""

import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from skills.odoo_skill import OdooAccountingSkill
from vault_manager import VaultManager

print("Creating VaultManager...")
vault = VaultManager(ROOT / "vault")

print("Creating OdooAccountingSkill...")
skill = OdooAccountingSkill(vault, {"mock_mode": True})

print("Testing pull_financial_summary...")
try:
    path = skill.pull_financial_summary()
    print(f"Success! Saved to: {path}")
except Exception as e:
    print(f"Error: {e}")

print("\nDone!")
