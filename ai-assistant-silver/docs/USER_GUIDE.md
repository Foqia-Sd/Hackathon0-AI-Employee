# Silver-tier Functional AI Assistant - User Guide

## Table of Contents

1. [Getting Started](#getting-started)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Core Concepts](#core-concepts)
5. [Common Workflows](#common-workflows)
6. [Advanced Features](#advanced-features)
7. [Troubleshooting](#troubleshooting)
8. [API Reference](#api-reference)

## Getting Started

The Silver-tier Functional AI Assistant is an advanced AI system that helps you manage tasks, information, and workflows through a file-based vault system and intelligent skill-based processing.

### Key Features

- **Vault System**: Centralized file-based storage for all items and data
- **Smart Classification**: Automatic categorization of incoming information
- **Workflow Automation**: Plan creation and execution with approval workflows
- **External Integration**: Connects with Gmail and LinkedIn
- **Audit Trail**: Complete logging of all actions for compliance
- **Error Recovery**: Automatic error handling and graceful degradation

## Installation

### Prerequisites

- Python 3.11 or higher
- pip or uv package manager
- 100MB disk space for vault storage
- Internet connection for external services (optional)

### Quick Start

```bash
# Install the assistant
pip install ai-assistant-silver

# Run the setup wizard
ai-assistant-setup

# Start the assistant
ai-assistant start
```

### Docker Installation

```bash
# Build Docker image
docker build -t ai-assistant-silver .

# Run container
docker run -v ~/.ai_assistant:/root/.ai_assistant ai-assistant-silver
```

## Configuration

### Initial Setup

The setup wizard will guide you through configuration:

```bash
ai-assistant-setup
```

You'll be prompted for:
1. Vault storage location
2. External service credentials
3. Backup settings
4. Security preferences

### Manual Configuration

Edit `~/.ai_assistant/config.json`:

```json
{
  "vault_path": "/path/to/vault",
  "credentials": {
    "gmail_email": "your-email@gmail.com",
    "linkedin_username": "your-linkedin"
  },
  "services": {
    "gmail": {
      "enabled": true,
      "poll_interval_minutes": 15
    },
    "linkedin": {
      "enabled": true,
      "poll_interval_minutes": 60
    }
  },
  "backup": {
    "enabled": true,
    "path": "/path/to/backups",
    "frequency": "daily",
    "retention_days": 30
  },
  "security": {
    "credential_storage": "os_keychain",
    "encryption_enabled": true,
    "audit_logging_enabled": true
  }
}
```

## Core Concepts

### Items

Items represent tasks, requests, or pieces of information. Each item has:

- **Content**: The main information
- **Status**: Current state (inbox, needs_action, processing, done, archived)
- **Category**: Classification (email, business, study, personal)
- **Priority**: Urgency level (1-5)
- **Source**: Where it came from (email, manual, etc.)
- **Tags**: Custom categorization labels

### Plans

Plans are structured sequences of steps to achieve a goal. They include:

- **Steps**: Individual tasks with dependencies
- **Status**: Workflow state (draft, approved, in_progress, completed)
- **Progress**: Percentage completion
- **Timeline**: Estimated duration

### Approval Requests

Actions requiring human authorization, such as:

- Publishing social media posts
- Sending emails
- Modifying sensitive data

### Vault Structure

```
~/.ai_assistant/vault/
├── Inbox/              # Newly received items
├── Needs_Action/       # Items requiring action
├── Done/               # Completed items
├── Plans/              # Plan documents
└── Approvals/          # Pending approvals
```

## Common Workflows

### Adding a New Item

```bash
# Via CLI
ai-assistant add "Follow up with John about project status"

# Via API
curl -X POST http://localhost:8000/api/items \
  -H "Content-Type: application/json" \
  -d '{"content": "New task", "priority": 3}'
```

### Creating a Plan

1. Open the dashboard
2. Click "New Plan"
3. Enter plan details
4. Add steps with dependencies
5. Submit for approval
6. Execute steps

### Classifying Items

Items are automatically classified. To manually adjust:

```bash
ai-assistant classify item_id business --priority 4
```

### Approving Actions

1. Check dashboard for pending approvals
2. Review action details
3. Click approve or reject
4. Action executes or fails accordingly

## Advanced Features

### Skill Chaining

The assistant can chain multiple skills:

```
Email → Process → Classify → Route → Execute
```

### Custom Workflows

Define custom workflows in `~/.ai_assistant/workflows.json`:

```json
{
  "linkedin_posting": {
    "steps": [
      {"skill": "inbox_processor"},
      {"skill": "classifier"},
      {"skill": "content_drafter"},
      {"skill": "approval_requester"},
      {"skill": "linkedin_connector"}
    ]
  }
}
```

### Scheduling

Schedule recurring tasks:

```bash
ai-assistant schedule "weekly-report" --cron "0 9 * * MON"
```

## Troubleshooting

### Vault Access Issues

```bash
# Check vault status
ai-assistant status

# Verify vault permissions
ls -la ~/.ai_assistant/vault/

# Rebuild vault index
ai-assistant repair-vault
```

### External Service Failures

```bash
# Check service status
ai-assistant health-check

# View error logs
ai-assistant logs --level ERROR --tail 100

# Force resync
ai-assistant sync-services --force
```

### Performance Issues

```bash
# View performance metrics
ai-assistant metrics

# Optimize vault
ai-assistant optimize-vault

# Check disk space
du -sh ~/.ai_assistant/
```

## API Reference

### Items Endpoints

```
GET    /api/items              - List all items
POST   /api/items              - Create new item
GET    /api/items/<id>         - Get item details
PUT    /api/items/<id>         - Update item
DELETE /api/items/<id>         - Delete item
POST   /api/items/<id>/approve - Approve item
```

### Plans Endpoints

```
GET    /api/plans              - List all plans
POST   /api/plans              - Create new plan
GET    /api/plans/<id>         - Get plan details
PUT    /api/plans/<id>         - Update plan
POST   /api/plans/<id>/start   - Start plan execution
POST   /api/plans/<id>/step    - Complete step
```

### Health & Status

```
GET    /api/health             - System health status
GET    /api/metrics            - System metrics
GET    /api/version            - Version information
```

### Security

All API endpoints require authentication. Use Bearer token:

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/api/items
```

## Best Practices

1. **Regular Backups**: Enable automatic daily backups
2. **Review Audit Trail**: Periodically check audit logs
3. **Rotate Credentials**: Update external service tokens regularly
4. **Monitor Health**: Check system health metrics weekly
5. **Archive Old Items**: Keep vault clean by archiving completed work
6. **Document Plans**: Add clear descriptions to plans for future reference
7. **Use Tags**: Organize items with consistent tagging strategy

## Support & Resources

- **Documentation**: https://ai-assistant.readthedocs.io
- **Issues**: https://github.com/anthropics/ai-assistant-silver/issues
- **Community**: https://community.ai-assistant.org

## License

This project is licensed under the MIT License. See LICENSE file for details.

---

**Last Updated**: 2026-01-21
**Version**: 0.1.0
