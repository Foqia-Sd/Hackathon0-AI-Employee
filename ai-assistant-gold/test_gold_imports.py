#!/usr/bin/env python3
"""Test Gold Tier imports"""

import sys
from pathlib import Path

# Add current directory to path
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

print("Testing Gold Tier imports...")

# Test Odoo Connector
try:
    from mcp.odoo_connector import OdooConnector
    print("✓ OdooConnector: OK")
except Exception as e:
    print(f"✗ OdooConnector: {e}")

# Test Facebook Connector
try:
    from mcp.facebook_connector import FacebookConnector
    print("✓ FacebookConnector: OK")
except Exception as e:
    print(f"✗ FacebookConnector: {e}")

# Test Odoo Watcher
try:
    from watchers.odoo_watcher import OdooWatcher
    print("✓ OdooWatcher: OK")
except Exception as e:
    print(f"✗ OdooWatcher: {e}")

# Test Facebook Watcher
try:
    from watchers.facebook_watcher import FacebookWatcher
    print("✓ FacebookWatcher: OK")
except Exception as e:
    print(f"✗ FacebookWatcher: {e}")

# Test Odoo Skill
try:
    from skills.odoo_skill import OdooAccountingSkill
    print("✓ OdooAccountingSkill: OK")
except Exception as e:
    print(f"✗ OdooAccountingSkill: {e}")

# Test Social Media Skill
try:
    from skills.social_media_skill import SocialMediaSkill
    print("✓ SocialMediaSkill: OK")
except Exception as e:
    print(f"✗ SocialMediaSkill: {e}")

print("\nAll tests complete!")
