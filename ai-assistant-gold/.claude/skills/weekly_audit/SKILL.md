---
name: weekly_audit
description: Generate a comprehensive weekly business and accounting audit report, then produce a CEO executive briefing from it.
---

# Weekly Audit Skill

## Purpose
Generate the weekly business audit and CEO briefing. This is the primary Gold Tier reporting workflow.

## When to Use
- Every Monday morning (scheduled via cron)
- When user asks for a business summary or weekly report
- Before generating the CEO briefing
- After running all watchers to capture the week's activity

## Workflow (run in order)

### Step 1: Generate Weekly Audit
```python
from skills.weekly_audit_skill import WeeklyAuditSkill
skill = WeeklyAuditSkill(vault_manager, config)
audit_path = skill.generate_weekly_audit()
# Saves to vault/Audit_Reports/weekly_audit_<date>.md
```

### Step 2: Generate CEO Briefing
```python
from skills.ceo_briefing_skill import CEOBriefingSkill
briefing_skill = CEOBriefingSkill(vault_manager, config)
briefing_path = briefing_skill.generate_briefing(audit_path)
# Saves to vault/CEO_Briefings/ceo_briefing_<date>.md
```

### Or use the CLI (recommended)
```bash
python cli_orchestrator.py --weekly-audit
```

## What the Audit Covers
1. **Vault Activity** — item counts per folder
2. **Accounting Summary** — Odoo invoices and account balances
3. **Social Media Activity** — posts and engagement this week
4. **Audit Log Summary** — action counts, success rates, top actions
5. **Pending Action Items** — items in vault/Needs_Action/

## Output Locations
- Audit: `vault/Audit_Reports/weekly_audit_<date>.md`
- Briefing: `vault/CEO_Briefings/ceo_briefing_<date>.md`
