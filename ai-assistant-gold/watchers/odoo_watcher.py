"""
Odoo Watcher for Gold-tier AI Assistant
Monitors Odoo ERP for new invoices, payments, and accounting events.
"""

import json
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path

# Support running from root directory
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from watchers.base_watcher import BaseWatcher, WatchResult
from vault_manager import VaultManager
from models import Item


class OdooWatcher(BaseWatcher):
    """
    Odoo watcher that polls Odoo JSON-RPC API for accounting events
    including new invoices, payments, and financial changes.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any]):
        super().__init__("OdooWatcher", vault_manager, config)

        # Odoo-specific configuration
        self.odoo_url = config.get('url', 'http://localhost:8069')
        self.odoo_db = config.get('db', 'odoo')
        self.odoo_username = config.get('username', 'admin')
        self.odoo_password = config.get('password', 'admin')
        self.mock_mode = config.get('mock_mode', True)
        self.poll_interval = config.get('poll_interval', 600)  # 10 minutes default
        self.days_back = config.get('days_back', 1)  # How many days back to look

        # Event types to monitor
        self.monitor_invoices = config.get('monitor_invoices', True)
        self.monitor_payments = config.get('monitor_payments', True)
        self.monitor_journal_entries = config.get('monitor_journal_entries', False)

    def _perform_watch(self) -> WatchResult:
        """
        Perform a single watch operation to check for Odoo accounting events.

        Returns:
            WatchResult containing success status, items found, and metadata
        """
        try:
            # Import connector
            from mcp.odoo_connector import OdooConnector
            connector = OdooConnector({
                'url': self.odoo_url,
                'db': self.odoo_db,
                'username': self.odoo_username,
                'password': self.odoo_password,
                'mock_mode': self.mock_mode,
            })

            # Authenticate
            connector.authenticate()

            items = []

            # Monitor invoices
            if self.monitor_invoices:
                invoice_items = self._check_new_invoices(connector)
                items.extend(invoice_items)

            # Monitor payments
            if self.monitor_payments:
                payment_items = self._check_new_payments(connector)
                items.extend(payment_items)

            # Monitor journal entries
            if self.monitor_journal_entries:
                journal_items = self._check_journal_entries(connector)
                items.extend(journal_items)

            # Add financial summary item
            summary_item = self._create_financial_summary_item(connector)
            if summary_item:
                items.append(summary_item)

            return WatchResult(
                success=True,
                items=items,
                message=f"Found {len(items)} Odoo accounting events",
                metadata={
                    'items_created': len(items),
                    'mock_mode': self.mock_mode,
                    'odoo_url': self.odoo_url,
                }
            )

        except Exception as e:
            return WatchResult(
                success=False,
                items=[],
                message=f"Error watching Odoo: {str(e)}",
                metadata={'error': str(e)}
            )

    def _check_new_invoices(self, connector: Any) -> List[Item]:
        """
        Check for new invoices in Odoo.

        Args:
            connector: OdooConnector instance

        Returns:
            List of Item objects for new invoices
        """
        items = []
        try:
            # Get recent invoices
            invoices = connector.list_invoices(state='posted', limit=20)

            for invoice in invoices:
                item = self._convert_invoice_to_item(invoice, 'posted')
                if item:
                    items.append(item)

            # Also check draft invoices
            draft_invoices = connector.list_invoices(state='draft', limit=10)
            for invoice in draft_invoices:
                item = self._convert_invoice_to_item(invoice, 'draft')
                if item:
                    items.append(item)

        except Exception as e:
            print(f"Error checking invoices: {str(e)}")

        return items

    def _check_new_payments(self, connector: Any) -> List[Item]:
        """
        Check for new payments in Odoo.

        Args:
            connector: OdooConnector instance

        Returns:
            List of Item objects for new payments
        """
        items = []
        try:
            # Get account moves with payment state
            # This is a simplified check - in production you'd query payment records
            invoices = connector.list_invoices(state='posted', limit=50)

            for invoice in invoices:
                payment_state = invoice.get('payment_state', 'not_paid')
                if payment_state == 'paid':
                    item = self._convert_payment_to_item(invoice)
                    if item:
                        items.append(item)

        except Exception as e:
            print(f"Error checking payments: {str(e)}")

        return items

    def _check_journal_entries(self, connector: Any) -> List[Item]:
        """
        Check for new journal entries in Odoo.

        Args:
            connector: OdooConnector instance

        Returns:
            List of Item objects for journal entries
        """
        items = []
        try:
            # Get account moves (journal entries)
            # This would use a custom RPC call in production
            pass
        except Exception as e:
            print(f"Error checking journal entries: {str(e)}")

        return items

    def _convert_invoice_to_item(self, invoice: Dict[str, Any], state: str) -> Optional[Item]:
        """
        Convert an Odoo invoice to an Item.

        Args:
            invoice: Invoice data from Odoo
            state: Invoice state ('draft' or 'posted')

        Returns:
            Item object or None if conversion fails
        """
        try:
            invoice_id = invoice.get('id', 'unknown')
            invoice_name = invoice.get('name', f'INV-{invoice_id}')
            partner = invoice.get('partner_id', ['Unknown', 'Unknown Partner'])
            partner_name = partner[1] if isinstance(partner, list) else str(partner)
            amount_total = invoice.get('amount_total', 0)
            invoice_date = invoice.get('invoice_date', datetime.now().strftime('%Y-%m-%d'))
            payment_state = invoice.get('payment_state', 'not_paid')

            # Create content
            status_icon = "✅" if state == 'posted' else "📝"
            content = f"""Odoo Invoice {status_icon}

Invoice: {invoice_name}
Customer: {partner_name}
Amount: ${amount_total:,.2f}
Date: {invoice_date}
Status: {state.upper()}
Payment State: {payment_state}
"""

            # Create metadata
            metadata = {
                'odoo_invoice_id': str(invoice_id),
                'odoo_invoice_name': str(invoice_name),
                'odoo_customer': str(partner_name),
                'odoo_amount': str(amount_total),
                'odoo_date': str(invoice_date),
                'odoo_state': str(state),
                'odoo_payment_state': str(payment_state),
                'source_type': 'odoo',
                'item_type': 'invoice',
                'mock_mode': str(self.mock_mode),
            }

            # Create item
            item = Item(
                content=content,
                source=f"odoo:invoice:{invoice_id}",
                metadata=metadata,
                tags=['odoo', 'accounting', 'invoice', state]
            )

            return item

        except Exception as e:
            print(f"Error converting invoice to item: {str(e)}")
            return None

    def _convert_payment_to_item(self, invoice: Dict[str, Any]) -> Optional[Item]:
        """
        Convert a payment record to an Item.

        Args:
            invoice: Invoice data with payment info

        Returns:
            Item object or None if conversion fails
        """
        try:
            invoice_id = invoice.get('id', 'unknown')
            invoice_name = invoice.get('name', f'INV-{invoice_id}')
            partner = invoice.get('partner_id', ['Unknown', 'Unknown Partner'])
            partner_name = partner[1] if isinstance(partner, list) else str(partner)
            amount_total = invoice.get('amount_total', 0)

            # Create content
            content = f"""Payment Received ✅

Invoice: {invoice_name}
Customer: {partner_name}
Amount Paid: ${amount_total:,.2f}
Status: PAID
"""

            # Create metadata
            metadata = {
                'odoo_invoice_id': str(invoice_id),
                'odoo_invoice_name': str(invoice_name),
                'odoo_customer': str(partner_name),
                'odoo_amount': str(amount_total),
                'source_type': 'odoo',
                'item_type': 'payment',
                'mock_mode': str(self.mock_mode),
            }

            # Create item
            item = Item(
                content=content,
                source=f"odoo:payment:{invoice_id}",
                metadata=metadata,
                tags=['odoo', 'accounting', 'payment']
            )

            return item

        except Exception as e:
            print(f"Error converting payment to item: {str(e)}")
            return None

    def _create_financial_summary_item(self, connector: Any) -> Optional[Item]:
        """
        Create an Item from Odoo financial summary.

        Args:
            connector: OdooConnector instance

        Returns:
            Item object or None if conversion fails
        """
        try:
            summary = connector.get_financial_summary()

            invoices_info = summary.get('invoices', {})
            posted_count = invoices_info.get('posted_count', 0)
            draft_count = invoices_info.get('draft_count', 0)
            total_revenue = invoices_info.get('total_posted_revenue', 0)
            draft_pipeline = invoices_info.get('total_draft_value', 0)

            # Create content
            content = f"""Odoo Financial Summary 💰

Posted Invoices: {posted_count}
Total Revenue: ${total_revenue:,.2f}
Draft Invoices: {draft_count}
Draft Pipeline: ${draft_pipeline:,.2f}

Account Balances:
"""

            accounts = summary.get('accounts', [])
            for acct in accounts[:5]:  # Show first 5 accounts
                acct_name = acct.get('name', 'N/A')
                acct_code = acct.get('code', '')
                acct_balance = acct.get('balance', 0)
                content += f"  - {acct_name} ({acct_code}): ${acct_balance:,.2f}\n"

            # Create metadata
            metadata = {
                'source_type': 'odoo',
                'item_type': 'financial_summary',
                'odoo_posted_invoices': str(posted_count),
                'odoo_total_revenue': str(total_revenue),
                'odoo_draft_invoices': str(draft_count),
                'odoo_draft_pipeline': str(draft_pipeline),
                'mock_mode': str(summary.get('mock_mode', self.mock_mode)),
            }

            # Create item
            item = Item(
                content=content,
                source=f"odoo:summary:{datetime.now().isoformat()}",
                metadata=metadata,
                tags=['odoo', 'accounting', 'financial_summary']
            )

            return item

        except Exception as e:
            print(f"Error creating financial summary item: {str(e)}")
            return None

    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the Odoo watcher.

        Returns:
            Dictionary with status information
        """
        status = super().get_status()
        status.update({
            'odoo_url': self.odoo_url,
            'odoo_db': self.odoo_db,
            'odoo_username': self.odoo_username,
            'mock_mode': self.mock_mode,
            'monitor_invoices': self.monitor_invoices,
            'monitor_payments': self.monitor_payments,
            'monitor_journal_entries': self.monitor_journal_entries,
        })
        return status


# Example usage and testing
if __name__ == "__main__":
    from ..vault_manager import VaultManager

    # Create a vault manager instance
    vault_path = Path("./vault")
    vault_mgr = VaultManager(vault_path)

    # Example configuration
    config = {
        'url': 'http://localhost:8069',
        'db': 'odoo',
        'username': 'admin',
        'password': 'admin',
        'mock_mode': True,  # Set to False when Odoo is running
        'poll_interval': 600,  # Poll every 10 minutes
        'days_back': 1,
        'monitor_invoices': True,
        'monitor_payments': True,
        'monitor_journal_entries': False,
    }

    # Create the Odoo watcher
    watcher = OdooWatcher(vault_mgr, config)

    print("Odoo Watcher initialized.")
    print(f"Mock mode: {watcher.mock_mode}")
    print(f"Odoo URL: {watcher.odoo_url}")
    print("To use this watcher in production:")
    print("1. Start Odoo with Docker Compose: docker-compose up -d")
    print("2. Set up your Odoo database and accounting module")
    print("3. Set mock_mode to False in config")

    # Test a single watch operation
    result = watcher.watch_once()
    print(f"\nWatch result: {result.message}")
    print(f"Items found: {len(result.items)}")

    for item in result.items:
        print(f"  - {item.source}: {item.content[:100]}...")
