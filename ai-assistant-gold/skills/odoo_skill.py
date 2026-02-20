"""
Odoo Accounting Skill — reads Odoo financial data and writes reports to the vault.
Wraps the OdooConnector MCP and saves results to vault/Accounting/.
"""

import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

# Support both package import and direct root-level import
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from vault_manager import VaultManager  # type: ignore
except ImportError:
    VaultManager = object  # type: ignore


class OdooAccountingSkill:
    """
    Agent Skill for Odoo accounting operations.
    Pulls financial data from Odoo and saves structured reports to the vault.
    Supports mock mode when Odoo is not running locally.
    """

    def __init__(self, vault_manager: VaultManager, config: Dict[str, Any] = None):
        self.vault_manager = vault_manager
        self.config = config or {"mock_mode": True}

        # Lazy import — works from root or package context
        from mcp.odoo_connector import OdooConnector  # type: ignore
        self.connector = OdooConnector(self.config)

        # Ensure vault/Accounting/ directory exists
        self.accounting_dir = Path(self.vault_manager.vault_path) / "Accounting"
        self.accounting_dir.mkdir(parents=True, exist_ok=True)

    def pull_financial_summary(self) -> str:
        """
        Pull a financial summary from Odoo and save it to the vault.

        Returns:
            Path to the saved summary file
        """
        self.connector.authenticate()
        summary = self.connector.get_financial_summary()

        now = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        filename = f"financial_summary_{now}.md"
        filepath = self.accounting_dir / filename

        lines = [
            f"# Financial Summary — {datetime.now().strftime('%Y-%m-%d')}",
            "",
            f"> Mock Mode: {summary.get('mock_mode', True)}",
            "",
            "## Invoices",
            "",
            f"- **Posted Invoices**: {summary['invoices']['posted_count']}",
            f"- **Total Revenue (Posted)**: ${summary['invoices']['total_posted_revenue']:,.2f}",
            f"- **Draft Invoices**: {summary['invoices']['draft_count']}",
            f"- **Draft Pipeline**: ${summary['invoices']['total_draft_value']:,.2f}",
            "",
            "## Account Balances",
            "",
        ]

        for acct in summary.get("accounts", []):
            lines.append(f"- **{acct.get('name')}** ({acct.get('code')}): ${acct.get('balance', 0):,.2f}")

        lines += ["", "---", f"*Generated: {datetime.now().isoformat()}*"]
        filepath.write_text("\n".join(lines), encoding="utf-8")

        print(f"[OdooAccountingSkill] Financial summary saved: {filepath}")
        return str(filepath)

    def generate_weekly_report(self) -> str:
        """
        Generate a full weekly accounting report and save to vault.

        Returns:
            Path to the saved report file
        """
        self.connector.authenticate()
        report_md = self.connector.generate_weekly_accounting_report()

        now = datetime.now().strftime("%Y-%m-%d")
        filename = f"weekly_accounting_report_{now}.md"
        filepath = self.accounting_dir / filename
        filepath.write_text(report_md, encoding="utf-8")

        print(f"[OdooAccountingSkill] Weekly report saved: {filepath}")
        return str(filepath)

    def create_invoice(
        self,
        partner_name: str,
        amount: float,
        description: str,
    ) -> Dict[str, Any]:
        """
        Create a new invoice in Odoo.

        Args:
            partner_name: Customer name
            amount: Invoice amount
            description: Line item description

        Returns:
            Invoice creation result dict
        """
        self.connector.authenticate()
        result = self.connector.create_invoice(partner_name, amount, description)

        # Log the invoice creation to vault
        log_path = self.accounting_dir / "invoice_log.md"
        log_entry = (
            f"\n- **{datetime.now().strftime('%Y-%m-%d %H:%M')}** | "
            f"Invoice #{result.get('id')} | {partner_name} | ${amount:,.2f} | {description}"
        )
        with open(log_path, "a", encoding="utf-8") as f:
            if log_path.stat().st_size == 0:
                f.write("# Invoice Log\n")
            f.write(log_entry)

        return result
