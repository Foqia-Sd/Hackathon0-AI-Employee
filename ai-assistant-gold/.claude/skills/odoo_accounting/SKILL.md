---
name: odoo_accounting
description: Interact with Odoo 19+ Community accounting system via JSON-RPC. Create invoices, pull financial summaries, and generate weekly accounting reports.
---

# Odoo Accounting Skill

## Purpose
Use this skill to interact with the Odoo accounting system. All operations are available in mock mode when Odoo is not running locally.

## When to Use
- User asks for financial data, invoices, or account balances
- Generating the weekly accounting report
- Creating a new invoice in Odoo
- Pulling financial data for the CEO briefing

## Available Operations

### Pull Financial Summary
```python
from skills.odoo_skill import OdooAccountingSkill
skill = OdooAccountingSkill(vault_manager, config)
filepath = skill.pull_financial_summary()
# Saves to vault/Accounting/financial_summary_<date>.md
```

### Generate Weekly Report
```python
filepath = skill.generate_weekly_report()
# Saves to vault/Accounting/weekly_accounting_report_<date>.md
```

### Create Invoice
```python
result = skill.create_invoice(
    partner_name="Acme Corp",
    amount=1500.00,
    description="Consulting services - February 2026"
)
```

## Configuration
Add to your config dict:
```json
{
  "odoo": {
    "url": "http://localhost:8069",
    "db": "odoo",
    "username": "admin",
    "password": "admin",
    "mock_mode": true
  }
}
```

Set `mock_mode: false` when Odoo is running locally.

## Output Location
All reports saved to `vault/Accounting/`.
