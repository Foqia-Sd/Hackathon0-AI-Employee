# System Architecture — Gold-tier AI Assistant

> **Version**: Gold Tier (v3.0)  
> **Last Updated**: 2026-02-18

---

## Overview

This AI assistant is a **vault-centric, skill-based autonomous agent** that monitors multiple external services, processes incoming information, generates plans, and takes actions — all with human-in-the-loop approval for sensitive operations.

The system is organized into four layers:

```
┌─────────────────────────────────────────────────────────────┐
│                     EXTERNAL SERVICES                       │
│  Gmail │ LinkedIn │ Facebook │ Instagram │ Twitter │ Odoo   │
└────────────────────────┬────────────────────────────────────┘
                         │ (Watchers poll every N seconds)
┌────────────────────────▼────────────────────────────────────┐
│                      WATCHER LAYER                          │
│  gmail_watcher  linkedin_watcher  facebook_watcher          │
│  instagram_watcher  twitter_watcher                         │
└────────────────────────┬────────────────────────────────────┘
                         │ (Items deposited as .md files)
┌────────────────────────▼────────────────────────────────────┐
│                       VAULT (Obsidian)                      │
│  /Inbox  /Needs_Action  /Plans  /Approvals  /Done           │
│  /Accounting  /Social_Media  /Audit_Reports  /CEO_Briefings │
│  /Audit_Logs  /Plans/RalphLoops                             │
└────────────────────────┬────────────────────────────────────┘
                         │ (Skills read/write vault)
┌────────────────────────▼────────────────────────────────────┐
│                      SKILL LAYER                            │
│  inbox_processor  task_classifier  plan_generator           │
│  content_drafter  scheduler  odoo_skill  social_media_skill │
│  weekly_audit_skill  ceo_briefing_skill                     │
│  ralph_wiggum_loop  error_recovery_skill                    │
└────────────────────────┬────────────────────────────────────┘
                         │ (Skills call MCP connectors)
┌────────────────────────▼────────────────────────────────────┐
│                      MCP CONNECTOR LAYER                    │
│  gmail_connector  linkedin_connector  facebook_connector    │
│  instagram_connector  twitter_connector  odoo_connector     │
└─────────────────────────────────────────────────────────────┘
```

---

## Component Descriptions

### Watchers (`watchers/`)
Polling-based monitors that fetch data from external services and deposit `Item` objects into `vault/Inbox/`.

| Watcher | Source | Poll Interval |
|---------|--------|---------------|
| `gmail_watcher.py` | Gmail API | 30s |
| `linkedin_watcher.py` | LinkedIn API | 5min |
| `facebook_watcher.py` | Facebook Graph API | 5min |
| `instagram_watcher.py` | Instagram Graph API | 5min |
| `twitter_watcher.py` | Twitter API v2 | 5min |

All watchers extend `BaseWatcher` and support mock mode.

### Vault (`vault/`)
The central data store — an Obsidian-compatible folder of Markdown and JSON files.

| Directory | Purpose |
|-----------|---------|
| `/Inbox` | Raw items from watchers |
| `/Needs_Action` | Items requiring processing or human review |
| `/Plans` | Generated execution plans |
| `/Approvals` | Approval requests and responses |
| `/Done` | Completed items |
| `/Accounting` | Odoo financial reports |
| `/Social_Media` | Social media post logs and summaries |
| `/Audit_Reports` | Weekly business audit reports |
| `/CEO_Briefings` | Executive briefing documents |
| `/Audit_Logs` | System action audit trail (JSONL + Markdown) |
| `/Plans/RalphLoops` | Ralph Wiggum loop execution logs |

### Skills (`skills/`)
Modular Python classes that implement AI agent capabilities.

| Skill | Purpose |
|-------|---------|
| `inbox_processor.py` | Routes inbox items to appropriate folders |
| `task_classifier.py` | Classifies items by type and priority |
| `plan_generator.py` | Generates structured execution plans |
| `content_drafter.py` | Drafts social media content |
| `scheduler.py` | Cron-based task scheduling |
| `odoo_skill.py` | Odoo accounting operations |
| `social_media_skill.py` | Cross-platform social media posting |
| `weekly_audit_skill.py` | Weekly business audit generation |
| `ceo_briefing_skill.py` | CEO executive briefing generation |
| `ralph_wiggum_loop.py` | Autonomous multi-step task loop |
| `error_recovery_skill.py` | Retry logic and graceful degradation |

### MCP Connectors (`mcp/`)
External service integrations. All support mock mode.

| Connector | API | Auth |
|-----------|-----|------|
| `gmail_connector.py` | Gmail API v1 | OAuth 2.0 |
| `linkedin_connector.py` | LinkedIn API v2 | OAuth 2.0 |
| `facebook_connector.py` | Facebook Graph API v19 | Page Access Token |
| `instagram_connector.py` | Instagram Graph API v19 | Page Access Token |
| `twitter_connector.py` | Twitter API v2 | OAuth 1.0a + Bearer |
| `odoo_connector.py` | Odoo JSON-RPC | Username/Password |

### Claude Skills (`.claude/skills/`)
Instruction files for the Claude AI agent to use the skills correctly.

| Skill Folder | Purpose |
|-------------|---------|
| `odoo_accounting/` | Odoo accounting operations |
| `social_poster/` | Cross-platform social posting |
| `weekly_audit/` | Weekly audit + CEO briefing |
| `ralph_wiggum/` | Autonomous loop |
| `error_recovery/` | Error handling patterns |

---

## Data Flow

### Standard Item Flow
```
External Service
    → Watcher (polls every N seconds)
    → vault/Inbox/ (Item saved as .md)
    → InboxProcessor (classifies, routes)
    → vault/Needs_Action/ (awaiting review)
    → PlanGenerator (creates Plan.md)
    → ApprovalChecker (waits for .approval file)
    → MCPConnector (executes action)
    → vault/Done/ (archived)
    → AuditLogger (logs to audit.jsonl)
```

### Weekly Audit Flow
```
WeeklyAuditSkill
    → reads vault/ folder stats
    → calls OdooConnector.get_financial_summary()
    → reads vault/Social_Media/post_log.md
    → reads vault/Audit_Logs/audit.jsonl
    → writes vault/Audit_Reports/weekly_audit_<date>.md

CEOBriefingSkill
    → reads latest weekly_audit_<date>.md
    → extracts KPIs, risks, wins
    → writes vault/CEO_Briefings/ceo_briefing_<date>.md
```

### Ralph Wiggum Loop Flow
```
RalphWiggumLoop.run(goal)
    → PLAN: decompose goal into steps
    → EXECUTE: call skill handler for each step
    → OBSERVE: check result
    → REFLECT: decide continue/stop/approve
    → REPEAT until done or approval needed
    → writes vault/Plans/RalphLoops/ralph_loop_<ts>.md
```

---

## Configuration

All credentials are stored in `config/` (gitignored).

```
config/
├── gmail_credentials.json      # Gmail OAuth client credentials
├── gmail_token.json            # Gmail OAuth token (auto-generated)
├── linkedin_token.json         # LinkedIn access token
├── facebook_config.json        # Facebook page token + page ID
├── instagram_config.json       # Instagram account ID + token
├── twitter_config.json         # Twitter API keys
└── odoo_config.json            # Odoo URL, DB, credentials
```

### Mock Mode
Every connector checks `mock_mode: true` in its config. When enabled:
- No real API calls are made
- Realistic mock data is returned
- System is fully demonstrable without credentials

---

## Scheduling

The `TaskScheduler` skill supports cron-based scheduling:

```python
scheduler.schedule_cron_task(
    name="weekly_audit",
    cron_expression="0 8 * * MON",  # Every Monday at 8am
    func=orchestrator.run_weekly_audit,
)
```

---

## Human-in-the-Loop

Sensitive actions require human approval:
1. Skill writes `vault/Approvals/<item>.approval_request`
2. Human reviews and creates `vault/Approvals/<item>.approval` with `APPROVED: <reason>`
3. `ApprovalChecker` detects the file and proceeds

The Ralph Wiggum loop also pauses at `request_approval` steps.

---

## Error Handling

The `ErrorRecoverySkill` wraps all external calls:
- **Retry**: Up to 3 attempts with exponential backoff (2s, 4s, 8s)
- **Fallback**: Optional backup function if all retries fail
- **Graceful degradation**: Returns default value instead of crashing
- **Logging**: All failures written to `vault/Needs_Action/error_<skill>_<ts>.md`
