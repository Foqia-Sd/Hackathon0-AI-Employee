"""
MCP Connectors for Gold-tier AI Assistant

Note: Some connectors require external dependencies:
- GmailConnector: google-auth, google-auth-oauthlib, google-api-python-client
- LinkedInMCPConnector: aiohttp
"""

# Core connectors (no external dependencies beyond stdlib)
from .facebook_connector import FacebookConnector
from .instagram_connector import InstagramConnector
from .twitter_connector import TwitterConnector
from .odoo_connector import OdooConnector, OdooConnectionError

# Optional connectors (require external dependencies)
__all__ = [
    'FacebookConnector',
    'InstagramConnector',
    'TwitterConnector',
    'OdooConnector',
    'OdooConnectionError',
    # 'GmailConnector',  # Requires: google-auth, google-auth-oauthlib, google-api-python-client
    # 'LinkedInMCPConnector',  # Requires: aiohttp
]
