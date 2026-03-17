# Gold Tier Implementation Guide

## Overview

The Gold Tier extends the Silver-tier AI Assistant with:
- **Facebook Integration**: Post to pages, monitor engagement, collect insights
- **Odoo ERP Integration**: Full accounting integration with Docker deployment
- **Enhanced Watchers**: Facebook, Instagram, Twitter, and Odoo monitoring
- **Advanced Skills**: Weekly audits, CEO briefings, Ralph Wiggum autonomous loops

## Quick Start

### 1. Install Dependencies

```bash
# Using uv (recommended)
uv sync

# Or with pip
pip install -e .
```

### 2. Configure Gold Tier Services

Create configuration files in `config/`:

#### Facebook Configuration (`config/facebook_config.json`)
```json
{
  "page_access_token": "",
  "page_id": "",
  "mock_mode": true
}
```

#### Odoo Configuration (`config/odoo_config.json`)
```json
{
  "url": "http://localhost:8069",
  "db": "odoo",
  "username": "admin",
  "password": "admin",
  "mock_mode": true
}
```

### 3. Start Odoo (Optional)

```bash
# Start Odoo with Docker Compose
docker-compose up -d

# Access Odoo at http://localhost:8069
```

### 4. Test Gold Tier Commands

```bash
# Check status
python cli_orchestrator.py --status

# Run Odoo watcher (mock mode)
python cli_orchestrator.py --odoo-watcher

# Run Facebook watcher (mock mode)
python cli_orchestrator.py --facebook-watcher

# Run all Gold Tier watchers
python cli_orchestrator.py --gold-watchers

# Pull Odoo financial summary
python cli_orchestrator.py --odoo-summary

# Post to social media
python cli_orchestrator.py --post-social "Hello from Gold Tier! 🚀"

# Generate weekly audit
python cli_orchestrator.py --weekly-audit

# Generate CEO briefing
python cli_orchestrator.py --ceo-briefing
```

## Architecture

### Gold Tier Components

```
┌─────────────────────────────────────────────────────────────┐
│                     EXTERNAL SERVICES                       │
│  Facebook │ Instagram │ Twitter │ Odoo ERP                 │
└────────────────────────┬────────────────────────────────────┘
                         │ (Watchers poll every N seconds)
┌────────────────────────▼────────────────────────────────────┐
│                      WATCHER LAYER                          │
│  facebook_watcher  instagram_watcher  twitter_watcher       │
│  odoo_watcher                                              │
└────────────────────────┬────────────────────────────────────┘
                         │ (Items deposited as .md files)
┌────────────────────────▼────────────────────────────────────┐
│                      VAULT (Obsidian)                       │
│  /Inbox  /Needs_Action  /Done  /Plans  /Approvals           │
│  /Accounting  /Social_Media  /Audit_Reports  /CEO_Briefings │
└────────────────────────┬────────────────────────────────────┘
                         │ (Skills read/write vault)
┌────────────────────────▼────────────────────────────────────┐
│                      SKILL LAYER                            │
│  odoo_skill  social_media_skill  weekly_audit_skill         │
│  ceo_briefing_skill  ralph_wiggum_loop                      │
└────────────────────────┬────────────────────────────────────┘
                         │ (Skills call MCP connectors)
┌────────────────────────▼────────────────────────────────────┐
│                   MCP CONNECTOR LAYER                       │
│  facebook_connector  instagram_connector  twitter_connector │
│  odoo_connector                                             │
└─────────────────────────────────────────────────────────────┘
```

### New CLI Commands

| Command | Description |
|---------|-------------|
| `--facebook-watcher` | Run Facebook watcher to collect page activity |
| `--odoo-watcher` | Run Odoo watcher to collect accounting events |
| `--gold-watchers` | Run all Gold Tier watchers (Facebook, Instagram, Twitter, Odoo) |
| `--odoo-summary` | Pull Odoo financial summary to vault/Accounting/ |
| `--post-social MESSAGE` | Post message to all social platforms |
| `--weekly-audit` | Generate weekly business audit + CEO briefing |
| `--ceo-briefing` | Generate CEO briefing from latest audit |
| `--ralph-loop GOAL` | Run Ralph Wiggum autonomous loop |

## Facebook Integration

### Features

- **Post to Facebook Pages**: Publish text and link posts
- **Read Page Insights**: Get followers, reach, engagement metrics
- **Monitor Recent Posts**: Track post performance (likes, comments)
- **Mock Mode**: Test without credentials

### Setup

1. **Create Facebook Business Account**
   - Go to [business.facebook.com](https://business.facebook.com)
   - Create or select your business

2. **Create Facebook Page**
   - Create a new Page or select existing one
   - Note the Page ID (found in Page Settings)

3. **Generate Page Access Token**
   - Go to [Facebook Graph API Explorer](https://developers.facebook.com/tools/explorer/)
   - Request permissions: `pages_manage_posts`, `pages_read_engagement`, `pages_show_list`
   - Generate token and copy it

4. **Update Configuration**
   ```json
   {
     "page_access_token": "YOUR_TOKEN",
     "page_id": "YOUR_PAGE_ID",
     "mock_mode": false
   }
   ```

### Usage Examples

```bash
# Test in mock mode
python cli_orchestrator.py --facebook-watcher

# Post to Facebook
python cli_orchestrator.py --post-social "Exciting news! 🎉 #AI"

# Generate social media summary
cat vault/Social_Media/social_media_summary_*.md
```

## Odoo Integration

### Features

- **Invoice Management**: List, create, and track invoices
- **Financial Reporting**: Account balances, revenue summaries
- **Accounting Events**: Monitor payments, journal entries
- **Docker Deployment**: One-command Odoo setup

### Docker Setup

```bash
# Start Odoo
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f odoo

# Stop Odoo
docker-compose down
```

### Initial Odoo Configuration

1. Access **http://localhost:8069**
2. Create database:
   - Database Name: `odoo`
   - Email: `admin@example.com`
   - Password: `admin`
3. Install **Invoicing** or **Accounting** module
4. Update `config/odoo_config.json`:
   ```json
   {
     "url": "http://localhost:8069",
     "db": "odoo",
     "username": "admin",
     "password": "admin",
     "mock_mode": false
   }
   ```

### Usage Examples

```bash
# Monitor Odoo for new invoices
python cli_orchestrator.py --odoo-watcher

# Pull financial summary
python cli_orchestrator.py --odoo-summary

# View accounting reports
cat vault/Accounting/financial_summary_*.md
cat vault/Accounting/weekly_accounting_report_*.md
```

## Vault Structure

Gold Tier adds these directories:

```
vault/
├── Accounting/           # Odoo financial reports
│   ├── financial_summary_*.md
│   ├── weekly_accounting_report_*.md
│   └── invoice_log.md
├── Social_Media/         # Social media activity
│   ├── post_log.md
│   └── social_media_summary_*.md
├── Audit_Reports/        # Weekly business audits
│   └── weekly_audit_*.md
└── CEO_Briefings/        # Executive summaries
    └── ceo_briefing_*.md
```

## Gold Tier Skills

### OdooAccountingSkill

```python
from skills.odoo_skill import OdooAccountingSkill

skill = OdooAccountingSkill(vault_manager, config)

# Pull financial summary
filepath = skill.pull_financial_summary()

# Generate weekly report
filepath = skill.generate_weekly_report()

# Create invoice
result = skill.create_invoice(
    partner_name="Acme Corp",
    amount=1500.00,
    description="Consulting services"
)
```

### SocialMediaSkill

```python
from skills.social_media_skill import SocialMediaSkill

skill = SocialMediaSkill(vault_manager, config)

# Post to all platforms
results = skill.post_to_all_platforms("Your message here")

# Generate summary
filepath = skill.generate_all_summaries()
```

### WeeklyAuditSkill

```python
from skills.weekly_audit_skill import WeeklyAuditSkill

skill = WeeklyAuditSkill(vault_manager, config)
filepath = skill.generate_weekly_audit()
```

### CEOBriefingSkill

```python
from skills.ceo_briefing_skill import CEOBriefingSkill

skill = CEOBriefingSkill(vault_manager, config)
filepath = skill.generate_briefing()
```

### RalphWiggumLoop

```python
from skills.ralph_wiggum_loop import RalphWiggumLoop

loop = RalphWiggumLoop(vault_manager, config)
state = loop.run("Create and post a LinkedIn update about our week")
```

## Testing

### Run All Tests

```bash
# Test imports
python test_gold_imports.py

# Test Odoo skill
python test_odoo_skill.py

# Test CLI commands
python cli_orchestrator.py --status
python cli_orchestrator.py --gold-watchers --test
python cli_orchestrator.py --odoo-summary
python cli_orchestrator.py --weekly-audit
```

### Verify Vault Output

```bash
# Check inbox items
ls -la vault/Inbox/

# Check accounting reports
ls -la vault/Accounting/

# Check social media logs
ls -la vault/Social_Media/

# Check audit reports
ls -la vault/Audit_Reports/

# Check CEO briefings
ls -la vault/CEO_Briefings/
```

## Troubleshooting

### Import Errors

```bash
# Test imports
python test_gold_imports.py

# If models import fails, ensure models.py exists at root
ls models.py vault_manager.py
```

### Metadata Validation Errors

The Item model requires string values for metadata. Watchers automatically convert values.

### Odoo Connection Issues

```bash
# Check if Odoo is running
docker-compose ps

# Check logs
docker-compose logs odoo

# Restart Odoo
docker-compose restart odoo
```

### Facebook API Errors

- Verify Page Access Token is valid
- Check Page ID is correct
- Ensure permissions include `pages_manage_posts`
- Test in mock mode first

## Best Practices

1. **Always test in mock mode first** before connecting to production APIs
2. **Use Docker for Odoo** to avoid complex local installation
3. **Backup databases regularly** (Odoo PostgreSQL data)
4. **Review posts before publishing** using approval workflow
5. **Monitor vault directories** for collected items
6. **Keep credentials secure** (never commit config files to git)

## Next Steps

1. **Configure Production Credentials**
   - Facebook Page Access Token
   - Odoo production instance

2. **Set Up Automated Monitoring**
   - Schedule watchers with cron or Task Scheduler
   - Configure alert thresholds

3. **Enable Approval Workflows**
   - Set up approval gates for sensitive actions
   - Configure notification channels

4. **Customize Skills**
   - Add custom report templates
   - Extend watcher functionality

---

**Generated**: 2026-03-12  
**Version**: Gold Tier v3.0  
**Status**: ✅ Complete and Tested
