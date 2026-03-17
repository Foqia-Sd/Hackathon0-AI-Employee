"""
Skills for Gold-tier AI Assistant

Note: Import individual skills directly for best compatibility:
  from skills.odoo_skill import OdooAccountingSkill
  from skills.social_media_skill import SocialMediaSkill
"""

import sys
from pathlib import Path

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# Core skills (no relative imports)
from .inbox_processor import InboxProcessor
from .classifier import Classifier, ContentRouter
from .plan_generator import PlanGeneratorSkill

# Optional skills (import directly to avoid issues)
# from .skill_documenter import SkillDocumenter
# from .odoo_skill import OdooAccountingSkill
# from .social_media_skill import SocialMediaSkill
# from .weekly_audit_skill import WeeklyAuditSkill
# from .ceo_briefing_skill import CEOBriefingSkill
# from .ralph_wiggum_loop import RalphWiggumLoop
# from .error_recovery_skill import ErrorRecoverySkill

__all__ = [
    'InboxProcessor',
    'Classifier',
    'ContentRouter',
    'PlanGeneratorSkill',
]