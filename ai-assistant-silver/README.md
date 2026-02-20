# Silver-Tier Functional AI Assistant

A file-based, polling-driven AI assistant for managing tasks, processing information, and executing gated workflows. No web UI—everything is CLI-driven and vault-based.

## Quick Start

### Setup
```bash
# Create virtual environment (optional but recommended)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .

# Verify structure
ls watchers/ skills/ mcp/ vault/
```

### Run End-to-End

```bash
# 1. Show current status
python cli_orchestrator.py --status

# 2. Run full orchestration loop (watchers → process → dashboard)
python cli_orchestrator.py --full-loop --test

# 3. Check dashboard
cat vault/Dashboard.md

# 4. Verify workflow
ls -la vault/Inbox vault/Needs_Action vault/Done
```

## Components

### Watchers (`watchers/`)
Polls external sources and writes to `vault/Inbox/`:

- **gmail_watcher.py**: Polls Gmail inbox, extracts emails
- **linkedin_watcher.py**: Polls LinkedIn feed, extracts content
- **base_watcher.py**: Abstract base class for custom watchers

Usage:
```bash
python -m watchers.gmail_watcher --interval 5min
python -m watchers.linkedin_watcher --interval 10min
```

### Skills (`skills/`)
Processes items through the workflow pipeline:

- **inbox_processor.py**: Parses raw Inbox items, extracts content
- **classifier.py**: Categorizes items by type/priority
- **plan_generator.py**: Creates multi-step execution plans
- **skill_documenter.py**: Generates skill documentation
- **content_drafter.py**: Drafts actionable responses
- **scheduler.py**: Schedules recurring tasks

### MCP Connectors (`mcp/`)
Gated external actions via Model Context Protocol:

- **gmail_connector.py**: Send emails (requires approval in `vault/Approvals/`)
- **linkedin_connector.py**: Post updates (requires approval in `vault/Approvals/`)

### Vault (`vault/`)
File-based state management:

```
vault/
├── Inbox/              # Raw items from watchers
├── Needs_Action/       # Classified items pending action
├── Plans/              # Generated execution plans
├── Approvals/          # Approval gates for sensitive actions
├── Done/               # Completed items
└── Dashboard.md        # Real-time status summary
```

## Workflow

```
Watchers → Inbox
     ↓
Inbox Processor → Extract/Enrich
     ↓
Classifier → Categorize
     ↓
Plan Generator → Create Plans
     ↓
Approval Checker → Gated?
     ├─ Yes → vault/Approvals/ → Wait for approval file
     └─ No → Execute
     ↓
MCP Executor → Take external action
     ↓
Done → Archive
     ↓
Dashboard → Real-time status
```

## CLI Commands

### Process Inbox
```bash
python cli_orchestrator.py --process-inbox
```
Runs the full skill pipeline:
1. Process raw inbox items
2. Classify by category
3. Generate plans for multi-step items
4. Check for required approvals
5. Execute approved items
6. Update dashboard

### Run Watchers
```bash
python cli_orchestrator.py --run-watchers
python cli_orchestrator.py --run-watchers --test  # Create dummy data
```
Polls configured watchers and writes items to `vault/Inbox/`.

### Full Orchestration Loop
```bash
python cli_orchestrator.py --full-loop
python cli_orchestrator.py --full-loop --test
python cli_orchestrator.py --full-loop --count 5  # Run 5 iterations
```
Combines watchers and processing into single command.

### Check Status
```bash
python cli_orchestrator.py --status
```
Displays counts for each vault directory.

## Approval Workflow

To approve an item for execution:

```bash
# Create approval file in vault/Approvals/
echo "APPROVED: send_email" > vault/Approvals/test_item.eml.approval

# Run orchestrator—approved items execute via MCP
python cli_orchestrator.py --process-inbox
```

## Testing

### Manual Verification Steps

```bash
# 1. Create test inbox item
echo "Test task content" > vault/Inbox/task-001.txt

# 2. Process through pipeline
python cli_orchestrator.py --process-inbox

# 3. Check Needs_Action
ls -la vault/Needs_Action/

# 4. Approve an item
echo "APPROVED" > vault/Approvals/task-001.txt.approval

# 5. Execute approved items
python cli_orchestrator.py --process-inbox

# 6. Verify completion
ls -la vault/Done/

# 7. Check dashboard
cat vault/Dashboard.md
```

### Run with Test Data

```bash
# Simulate 3 watcher runs + processing each time
python cli_orchestrator.py --full-loop --test --count 3

# Check generated items
ls -la vault/Inbox/
ls -la vault/Needs_Action/
ls -la vault/Done/
cat vault/Dashboard.md
```

## Configuration

### Watcher Configuration (`config/watchers.json`)
```json
{
  "gmail": {
    "enabled": true,
    "poll_interval": "5min",
    "oauth_credentials": "config/gmail_credentials.json"
  },
  "linkedin": {
    "enabled": true,
    "poll_interval": "10min",
    "api_key": "your-api-key"
  }
}
```

### Skills Configuration (`config/skills.json`)
```json
{
  "approval_required": ["email_send", "linkedin_post"],
  "auto_approve": ["internal_tasks"],
  "plan_on_category": ["multi_step"]
}
```

### MCP Configuration (`config/mcp.json`)
```json
{
  "connectors": {
    "gmail": {
      "type": "email",
      "requires_approval": true
    },
    "linkedin": {
      "type": "social",
      "requires_approval": true
    }
  }
}
```

## Logging

Logs are written to `logs/` directory with rotation:

```bash
# View live logs
tail -f logs/assistant.log

# Check error logs
grep ERROR logs/assistant.log
```

## Architecture Trade-offs

| Aspect | Chosen | Alternative | Rationale |
|--------|--------|-------------|-----------|
| Scheduling | Polling (CLI) | Cron/Windows Task Scheduler | Simpler, no OS config, portable, verifiable in repo |
| File Format | JSON + MD | YAML/TOML | Human-readable, wide support |
| State Storage | Filesystem | Database | No external dependencies, version-controllable |
| Approval | Manual file | External system | Aligned with CLI/file-first principles |
| Execution | Synchronous | Async/queue | Simpler, deterministic, easier to debug |

## Extending

### Add a New Watcher

```python
# watchers/custom_watcher.py
from watchers.base_watcher import BaseWatcher

class CustomWatcher(BaseWatcher):
    def watch(self):
        """Poll custom source"""
        # Fetch data
        # Create Item objects
        # Write to vault/Inbox/
        return items
```

### Add a New Skill

```python
# skills/custom_skill.py
class CustomSkill:
    def process(self, item):
        """Transform item"""
        # Extract content
        # Generate output
        # Return result
        pass
```

### Add a New MCP Connector

```python
# mcp/custom_connector.py
class CustomConnector:
    def execute(self, action, approval_required=False):
        """Execute external action"""
        # Check approval if required
        # Perform action
        # Log result
        pass
```

## Files Structure

```
.
├── cli_orchestrator.py          # Main entry point
├── watchers/                    # Watcher implementations
│   ├── __init__.py
│   ├── base_watcher.py         # Abstract base
│   ├── gmail_watcher.py        # Email polling
│   └── linkedin_watcher.py     # Social media polling
├── skills/                      # Skill implementations
│   ├── __init__.py
│   ├── inbox_processor.py      # Raw data processing
│   ├── classifier.py           # Categorization
│   ├── plan_generator.py       # Plan creation
│   ├── content_drafter.py      # Response drafting
│   ├── scheduler.py            # Task scheduling
│   └── skill_documenter.py     # Self-documentation
├── mcp/                         # MCP connectors
│   ├── gmail_connector.py      # Email actions
│   └── linkedin_connector.py   # Social media actions
├── vault/                       # State & configuration
│   ├── Inbox/                  # Raw items
│   ├── Needs_Action/           # Classified items
│   ├── Plans/                  # Generated plans
│   ├── Approvals/              # Approval gates
│   ├── Done/                   # Completed items
│   └── Dashboard.md            # Status summary
├── config/                      # Configuration files
├── logs/                        # Application logs
├── tests/                       # Test suite
├── docs/                        # Documentation
├── README.md                    # This file
└── pyproject.toml              # Python project config
```

## Troubleshooting

### No items in Inbox
- Check if watchers are configured: `config/watchers.json`
- Run in test mode: `python cli_orchestrator.py --run-watchers --test`
- Check logs: `tail -f logs/assistant.log`

### Approvals not working
- Ensure `vault/Approvals/` exists: `mkdir -p vault/Approvals`
- Create approval file: `echo "APPROVED" > vault/Approvals/item.approval`
- Check filename matches item name exactly

### Skills not processing
- Verify `vault/Needs_Action/` has items
- Check Python path: `python -c "import skills; print(skills.__file__)"`
- Run with verbose logging: `python cli_orchestrator.py --process-inbox`

## Performance & Limits

- **Polling Interval**: Default 5min (configurable)
- **Batch Size**: Process up to 100 items per iteration
- **Concurrent Watchers**: Sequential (simplicity trade-off)
- **Plan Generation**: O(n) where n = items in Needs_Action
- **Approval Check**: O(m) where m = items in Approvals

## Security

- No secrets in code (use `.env` + `config/`)
- All external actions require explicit approval
- OAuth tokens stored in `config/` (add to `.gitignore`)
- Audit trail in `vault/Done/` + logs

## Support & Contributing

See `docs/` for:
- `quickstart.md` — 5-minute setup guide
- `architecture.md` — Design decisions
- `testing.md` — Test suite overview

For issues: Check logs, run in test mode, verify vault structure.

## License

See `LICENSE` file for details.
