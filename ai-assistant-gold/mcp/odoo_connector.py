"""
Odoo MCP Connector — integrates with Odoo 19+ Community via JSON-RPC.
Supports mock mode when Odoo is not running locally.
"""

import json
import urllib.request
import urllib.error
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path


class OdooConnectionError(Exception):
    """Raised when Odoo is unreachable."""
    pass


class OdooConnector:
    """
    MCP connector for Odoo 19+ Community (self-hosted).
    Uses Odoo's JSON-RPC API at /web/dataset/call_kw.
    Falls back to mock mode if Odoo is not reachable.
    """

    def __init__(self, config: Dict[str, Any]):
        self.url = config.get("url", "http://localhost:8069")
        self.db = config.get("db", "odoo")
        self.username = config.get("username", "admin")
        self.password = config.get("password", "admin")
        self.mock_mode = config.get("mock_mode", True)  # Default to mock if not configured
        self._uid: Optional[int] = None

    # ── Authentication ──────────────────────────────────────────────────────

    def authenticate(self) -> int:
        """Authenticate with Odoo and return the user ID."""
        if self.mock_mode:
            self._uid = 1
            return 1

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "db": self.db,
                "login": self.username,
                "password": self.password,
            },
        }
        result = self._rpc_call("/web/session/authenticate", payload)
        uid = result.get("uid")
        if not uid:
            raise OdooConnectionError("Authentication failed — check credentials.")
        self._uid = uid
        return uid

    def _ensure_authenticated(self):
        if self._uid is None:
            self.authenticate()

    # ── Core RPC ────────────────────────────────────────────────────────────

    def _rpc_call(self, endpoint: str, payload: Dict) -> Dict:
        """Make a JSON-RPC call to Odoo."""
        url = f"{self.url}{endpoint}"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = json.loads(resp.read())
                if "error" in result:
                    raise OdooConnectionError(f"Odoo RPC error: {result['error']}")
                return result.get("result", {})
        except urllib.error.URLError as e:
            raise OdooConnectionError(f"Cannot reach Odoo at {url}: {e}")

    def _call_kw(self, model: str, method: str, args: List, kwargs: Dict = None) -> Any:
        """Call a model method via /web/dataset/call_kw."""
        self._ensure_authenticated()
        if self.mock_mode:
            return self._mock_call_kw(model, method, args, kwargs or {})

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "model": model,
                "method": method,
                "args": args,
                "kwargs": kwargs or {},
            },
        }
        return self._rpc_call("/web/dataset/call_kw", payload)

    # ── Mock Mode ───────────────────────────────────────────────────────────

    def _mock_call_kw(self, model: str, method: str, args: List, kwargs: Dict) -> Any:
        """Return realistic mock data when Odoo is not running."""
        now = datetime.now().strftime("%Y-%m-%d")
        if model == "account.move" and method == "search_read":
            return [
                {"id": 1, "name": "INV/2026/0001", "partner_id": [1, "Acme Corp"], "amount_total": 1500.00, "state": "posted", "invoice_date": now},
                {"id": 2, "name": "INV/2026/0002", "partner_id": [2, "Beta Ltd"], "amount_total": 3200.00, "state": "draft", "invoice_date": now},
            ]
        if model == "account.move" and method == "create":
            return 42  # Mock new invoice ID
        if model == "account.account" and method == "search_read":
            return [
                {"id": 1, "name": "Cash", "code": "101000", "balance": 12500.00},
                {"id": 2, "name": "Accounts Receivable", "code": "121000", "balance": 4700.00},
            ]
        if model == "account.journal" and method == "search_read":
            return [
                {"id": 1, "name": "Customer Invoices", "type": "sale"},
                {"id": 2, "name": "Vendor Bills", "type": "purchase"},
            ]
        return []

    # ── Invoice Operations ───────────────────────────────────────────────────

    def list_invoices(self, state: str = "posted", limit: int = 20) -> List[Dict]:
        """
        List invoices from Odoo.

        Args:
            state: Filter by state ('draft', 'posted', 'cancel')
            limit: Max number of invoices to return
        """
        domain = [["move_type", "=", "out_invoice"]]
        if state:
            domain.append(["state", "=", state])

        return self._call_kw(
            "account.move",
            "search_read",
            [domain],
            {
                "fields": ["name", "partner_id", "amount_total", "state", "invoice_date", "payment_state"],
                "limit": limit,
                "order": "invoice_date desc",
            },
        )

    def create_invoice(
        self,
        partner_name: str,
        amount: float,
        description: str,
        currency: str = "USD",
    ) -> Dict:
        """
        Create a new customer invoice in Odoo.

        Args:
            partner_name: Customer name
            amount: Invoice amount
            description: Line item description
            currency: Currency code
        """
        if self.mock_mode:
            invoice_id = 99
            return {
                "id": invoice_id,
                "name": f"INV/2026/MOCK-{invoice_id}",
                "partner": partner_name,
                "amount": amount,
                "description": description,
                "state": "draft",
                "created_at": datetime.now().isoformat(),
                "mock": True,
            }

        self._ensure_authenticated()
        vals = {
            "move_type": "out_invoice",
            "invoice_line_ids": [
                (0, 0, {"name": description, "quantity": 1, "price_unit": amount})
            ],
        }
        invoice_id = self._call_kw("account.move", "create", [vals])
        return {"id": invoice_id, "partner": partner_name, "amount": amount}

    # ── Financial Summary ────────────────────────────────────────────────────

    def get_account_balances(self) -> List[Dict]:
        """Get current balances for all accounts."""
        return self._call_kw(
            "account.account",
            "search_read",
            [[]],
            {"fields": ["name", "code", "balance"], "limit": 50},
        )

    def get_financial_summary(self) -> Dict[str, Any]:
        """
        Generate a financial summary from Odoo data.

        Returns:
            Dict with revenue, receivables, invoice counts, and account balances
        """
        invoices = self.list_invoices(state="posted", limit=100)
        draft_invoices = self.list_invoices(state="draft", limit=100)
        accounts = self.get_account_balances()

        total_revenue = sum(inv.get("amount_total", 0) for inv in invoices)
        total_draft = sum(inv.get("amount_total", 0) for inv in draft_invoices)

        return {
            "generated_at": datetime.now().isoformat(),
            "mock_mode": self.mock_mode,
            "invoices": {
                "posted_count": len(invoices),
                "draft_count": len(draft_invoices),
                "total_posted_revenue": total_revenue,
                "total_draft_value": total_draft,
            },
            "accounts": accounts,
            "recent_invoices": invoices[:5],
        }

    def generate_weekly_accounting_report(self) -> str:
        """
        Generate a markdown accounting report for the past week.

        Returns:
            Markdown string of the weekly accounting report
        """
        summary = self.get_financial_summary()
        now = datetime.now().strftime("%Y-%m-%d")
        mock_note = "\n> ⚠️ **Mock Mode** — Odoo not connected. Data is simulated.\n" if self.mock_mode else ""

        lines = [
            f"# Weekly Accounting Report — {now}",
            "",
            mock_note,
            "## Revenue Summary",
            "",
            f"- **Posted Invoices**: {summary['invoices']['posted_count']}",
            f"- **Total Posted Revenue**: ${summary['invoices']['total_posted_revenue']:,.2f}",
            f"- **Draft Invoices**: {summary['invoices']['draft_count']}",
            f"- **Draft Pipeline Value**: ${summary['invoices']['total_draft_value']:,.2f}",
            "",
            "## Account Balances",
            "",
        ]

        for acct in summary["accounts"]:
            lines.append(f"- **{acct.get('name', 'N/A')}** ({acct.get('code', '')}): ${acct.get('balance', 0):,.2f}")

        lines += [
            "",
            "## Recent Invoices",
            "",
            "| Invoice | Partner | Amount | Status |",
            "|---------|---------|--------|--------|",
        ]

        for inv in summary["recent_invoices"]:
            partner = inv.get("partner_id", ["", "Unknown"])[1] if isinstance(inv.get("partner_id"), list) else inv.get("partner", "N/A")
            lines.append(f"| {inv.get('name', 'N/A')} | {partner} | ${inv.get('amount_total', 0):,.2f} | {inv.get('state', 'N/A')} |")

        lines += ["", "---", f"*Generated by AI Assistant Odoo Connector — {datetime.now().isoformat()}*"]
        return "\n".join(lines)


# ── Standalone usage ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    config = {
        "url": "http://localhost:8069",
        "db": "odoo",
        "username": "admin",
        "password": "admin",
        "mock_mode": True,  # Set False when Odoo is running
    }
    connector = OdooConnector(config)
    connector.authenticate()
    print(connector.generate_weekly_accounting_report())
