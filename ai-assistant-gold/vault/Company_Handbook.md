# Company Handbook

> This handbook defines the operating principles, workflows, and guidelines for the AI-assisted business assistant system.

---

## 1. Company Overview

**System Name**: Silver-Tier AI Assistant  
**Purpose**: Automate business communication monitoring, task planning, and LinkedIn content generation using AI agent skills.  
**Stack**: Python · Claude Code · Obsidian Vault · Gmail API · LinkedIn API · MCP Servers

---

## 2. Vault Structure

| Folder | Purpose |
|---|---|
| `/Inbox` | Raw items captured by Watchers (emails, LinkedIn posts) |
| `/Needs_Action` | Items requiring human or AI action |
| `/Plans` | AI-generated `Plan.md` files for task execution |
| `/Approvals` | Approval gate files for sensitive actions |
| `/Done` | Completed and archived items |

---

## 3. Agent Skills

All AI functionality is implemented as Claude Agent Skills located in `.claude/skills/`:

| Skill | Description |
|---|---|
| `inbox-processor` | Reads `/Inbox`, classifies items, moves to `/Needs_Action` |
| `task_classifier` | Categorises items by type (email, social, business) |
| `plan_generator` | Creates structured `Plan.md` files in `/Plans` |
| `approval_checker` | Checks `/Approvals` before executing sensitive MCP actions |
| `dashboard_updater` | Refreshes `Dashboard.md` with current vault status |

---

## 4. Watcher Scripts

Watchers poll external services and deposit items into `/Inbox`:

- **Gmail Watcher** (`watchers/gmail_watcher.py`) — OAuth2, polls unread emails
- **LinkedIn Watcher** (`watchers/linkedin_watcher.py`) — API-based, monitors network activity

---

## 5. MCP Servers

External actions are executed via MCP connectors in `mcp/`:

- **Gmail Connector** — sends emails on behalf of the user
- **LinkedIn Connector** — posts business content to LinkedIn

---

## 6. Human-in-the-Loop Approval Workflow

Sensitive actions (e.g. sending emails, posting to LinkedIn) require approval:

1. AI generates an action and writes a pending file to `/Approvals/`
2. Human reviews and creates an `.approval` file with a reason
3. The `approval_checker` skill detects the approval and triggers MCP execution
4. Item moves to `/Done`

---

## 7. Scheduling

Tasks are scheduled via `skills/scheduler.py` using cron expressions:

```
# Example: Run full workflow every hour
0 * * * *   python cli_orchestrator.py --full-loop

# Example: Run watchers every 15 minutes
*/15 * * * *  python cli_orchestrator.py --run-watchers
```

---

## 8. Running the System

```bash
# Show current vault status
python cli_orchestrator.py --status

# Run full pipeline (watchers → inbox → plans → approvals → done)
python cli_orchestrator.py --full-loop

# Process inbox only
python cli_orchestrator.py --process-inbox

# Test with dummy data
python cli_orchestrator.py --full-loop --test
```

---

## 9. Configuration

All credentials and config live in `config/`:

- `gmail_credentials.json` — Google OAuth2 credentials
- `gmail_token.json` — Cached Gmail access token
- `linkedin_token.json` — LinkedIn API access token

> ⚠️ Never commit credential files to version control. They are listed in `.gitignore`.

---

## 10. Code Standards

- All AI functionality must be implemented as **Agent Skills** in `.claude/skills/`
- Skills must be small, reusable, and focused on a single responsibility
- Vault is the single source of truth — all state is file-based
- Sensitive actions always require human approval before execution

---

*Last updated: 2026-02-18*
