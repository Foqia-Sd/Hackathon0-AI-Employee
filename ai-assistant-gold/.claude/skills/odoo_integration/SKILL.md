---
name: odoo_integration
description: Complete Odoo 19+ ERP integration including accounting watchers, invoice management, financial reporting, and Docker deployment support.
---

# Odoo Integration Skill (Gold Tier)

## Purpose
Complete Odoo 19+ Community Edition integration for the AI Assistant. Monitor accounting events, manage invoices, generate financial reports, and deploy Odoo via Docker Compose.

## Components

### 1. Odoo Connector (`mcp/odoo_connector.py`)
Direct JSON-RPC API integration with Odoo.

### 2. Odoo Watcher (`watchers/odoo_watcher.py`)
Polls Odoo for new invoices, payments, and accounting events.

### 3. Odoo Skill (`skills/odoo_skill.py`)
High-level skill for accounting operations and report generation.

## When to Use

### Odoo Watcher
- User wants to monitor Odoo for new invoices or payments
- Collecting accounting events automatically
- Gathering financial data for weekly reports

### Invoice Management
- Creating new customer invoices
- Listing existing invoices by status
- Tracking payment states

### Financial Reporting
- Generating weekly accounting reports
- Pulling account balances
- Preparing CEO briefing with financial metrics

### Docker Deployment
- Setting up Odoo locally for development
- Running Odoo in production with Docker Compose

## Available Operations

### Run Odoo Watcher (CLI)
```bash
python cli_orchestrator.py --odoo-watcher
```
Collects invoices, payments, and financial data from Odoo.

### Pull Financial Summary (CLI)
```bash
python cli_orchestrator.py --odoo-summary
```
Pulls current financial summary to vault/Accounting/.

### List Invoices (Python)
```python
from mcp.odoo_connector import OdooConnector

connector = OdooConnector(config)
connector.authenticate()

# Get posted invoices
invoices = connector.list_invoices(state='posted', limit=20)
for inv in invoices:
    print(f"{inv['name']}: ${inv['amount_total']} - {inv['state']}")

# Get draft invoices
drafts = connector.list_invoices(state='draft')
```

### Create Invoice (Python)
```python
result = connector.create_invoice(
    partner_name="Acme Corp",
    amount=1500.00,
    description="AI Assistant Consulting - March 2026",
    currency="USD"
)
print(f"Invoice created: {result['id']}")
```

### Get Financial Summary (Python)
```python
summary = connector.get_financial_summary()
print(f"Posted Invoices: {summary['invoices']['posted_count']}")
print(f"Total Revenue: ${summary['invoices']['total_posted_revenue']:,.2f}")
print(f"Draft Pipeline: ${summary['invoices']['total_draft_value']:,.2f}")
```

### Generate Weekly Accounting Report (Python)
```python
report = connector.generate_weekly_accounting_report()
# Returns markdown report string
```

### Use Odoo Skill (High-Level)
```python
from skills.odoo_skill import OdooAccountingSkill

skill = OdooAccountingSkill(vault_manager, config)

# Pull and save financial summary
filepath = skill.pull_financial_summary()

# Generate and save weekly report
filepath = skill.generate_weekly_report()

# Create invoice
result = skill.create_invoice(
    partner_name="Beta Ltd",
    amount=2500.00,
    description="Software Development Services"
)
```

## Configuration

Create `config/odoo_config.json`:
```json
{
  "url": "http://localhost:8069",
  "db": "odoo",
  "username": "admin",
  "password": "admin",
  "mock_mode": false,
  "connection": {
    "timeout": 30,
    "retry_attempts": 3,
    "retry_delay": 2
  },
  "features": {
    "invoices": true,
    "account_balances": true,
    "financial_reports": true,
    "create_invoice": true
  }
}
```

## Docker Deployment

### Start Odoo with Docker Compose

```bash
# Start Odoo and PostgreSQL
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f odoo
```

### Access Odoo

1. Open browser to **http://localhost:8069**
2. Create database:
   - Database Name: `odoo`
   - Email: `admin@example.com`
   - Password: `admin`
3. Install **Invoicing** or **Accounting** module

### Common Docker Commands

```bash
# Stop Odoo
docker-compose down

# Restart Odoo
docker-compose restart

# Reset everything (WARNING: deletes all data)
docker-compose down -v
docker-compose up -d

# Backup database
docker exec ai-assistant-postgres pg_dump -U odoo odoo > backup.sql

# Restore database
docker exec -i ai-assistant-postgres psql -U odoo odoo < backup.sql
```

## Output Locations

- **Inbox Items**: `vault/Inbox/odoo_*.eml` (from watcher)
- **Financial Summaries**: `vault/Accounting/financial_summary_*.md`
- **Weekly Reports**: `vault/Accounting/weekly_accounting_report_*.md`
- **Invoice Log**: `vault/Accounting/invoice_log.md`
- **Audit Reports**: `vault/Audit_Reports/weekly_audit_*.md` (includes Odoo data)

## Example Workflow

### 1. Start Odoo
```bash
# Start Odoo with Docker
docker-compose up -d

# Wait for Odoo to be ready
docker-compose logs -f odoo
```

### 2. Configure Connection
```json
{
  "odoo": {
    "url": "http://localhost:8069",
    "db": "odoo",
    "username": "admin",
    "password": "admin",
    "mock_mode": false
  }
}
```

### 3. Monitor Accounting Events
```bash
# Run Odoo watcher to collect invoices and payments
python cli_orchestrator.py --odoo-watcher

# Check inbox for collected items
ls vault/Inbox/
```

### 4. Generate Financial Report
```bash
# Pull financial summary
python cli_orchestrator.py --odoo-summary

# View the report
cat vault/Accounting/financial_summary_*.md
```

### 5. Create Invoice via Ralph Wiggum Loop
```bash
# Autonomous invoice creation
python cli_orchestrator.py --ralph-loop "Create an invoice for Acme Corp for $5000 consulting services"
```

## Data Models

### Invoice Record
```python
{
    "id": 1,
    "name": "INV/2026/0001",
    "partner_id": [1, "Acme Corp"],
    "amount_total": 1500.00,
    "state": "posted",  # draft, posted, cancel
    "invoice_date": "2026-03-12",
    "payment_state": "not_paid"  # not_paid, paid, partial
}
```

### Account Balance
```python
{
    "id": 1,
    "name": "Cash",
    "code": "101000",
    "balance": 12500.00
}
```

## Error Handling

All operations support graceful degradation:
- **Mock Mode**: Returns realistic fake data when Odoo unavailable
- **Retry Logic**: Automatic retries on connection failures
- **Error Logging**: Failures logged to `vault/Needs_Action/`

## Best Practices

1. **Always use Docker for local development**
2. **Test in mock mode before connecting to production**
3. **Backup database regularly**
4. **Use approval workflow for invoice creation**
5. **Review financial reports before sharing**
6. **Keep credentials secure** (never commit to git)

## Troubleshooting

### Cannot Connect to Odoo
```bash
# Check if Odoo is running
docker-compose ps

# Check logs
docker-compose logs odoo

# Restart Odoo
docker-compose restart odoo
```

### Authentication Failed
- Verify username/password in `config/odoo_config.json`
- Check database name matches
- Ensure Odoo has finished initialization

### Module Not Found
- Install Accounting/Invoicing module in Odoo
- Go to Apps > Search "Accounting" > Install

## Related Skills

- **weekly_audit**: Includes Odoo financial data in reports
- **ceo_briefing**: Summarizes financial performance
- **ralph_wiggum**: Autonomous multi-step accounting tasks
- **error_recovery**: Handles Odoo connection failures

---
*Generated for Gold-tier AI Assistant — Odoo 19+ Community Edition*
