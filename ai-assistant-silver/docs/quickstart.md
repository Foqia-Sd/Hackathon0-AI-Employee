# Quickstart Guide: Silver-tier AI Assistant

## Prerequisites

- Node.js 18+ or Python 3.9+
- Access to command line/terminal
- Gmail account with API access configured
- LinkedIn account (optional, for LinkedIn features)

## Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd ai-assistant-silver
```

### 2. Install Dependencies
For Node.js version:
```bash
npm install
```

For Python version:
```bash
pip install -r requirements.txt
```

### 3. Configure Environment
Copy the example configuration:
```bash
cp config/settings.example.json config/settings.json
```

Edit `config/settings.json` to match your preferences.

## Initial Setup

### 1. Vault Initialization
The system will automatically create the vault structure on first run:
```
vault/
├── Inbox/
├── Needs_Action/
├── Done/
├── Plans/
├── Approvals/
└── Dashboard.md
```

### 2. Authentication Setup
Configure Gmail API access:
1. Go to Google Cloud Console
2. Create a new project or select existing one
3. Enable Gmail API
4. Create credentials (OAuth 2.0 Client ID)
5. Download credentials JSON file
6. Place in `config/gmail-credentials.json`

### 3. Run Initial Setup
```bash
npm run setup  # For Node.js
# or
python setup.py  # For Python
```

## Basic Usage

### 1. Start the System
```bash
npm start  # For Node.js
# or
python main.py  # For Python
```

### 2. Add Items to Inbox
Place files or notes in the `vault/Inbox/` directory, or use the CLI:
```bash
./cli.js inbox:add "Follow up with client about project"
```

### 3. Monitor the Dashboard
Check `vault/Dashboard.md` for system status and pending items.

### 4. Process Approvals
Review items in `vault/Approvals/` and either:
- Move to `vault/Needs_Action/` to approve
- Move to `vault/Done/` to reject

## Key Commands

### CLI Commands
```bash
# Add item to inbox
./cli.js inbox:add "Your task here"

# Check system status
./cli.js status

# Process pending items
./cli.js process

# Force a scan of external sources
./cli.js scan:external

# View dashboard
./cli.js dashboard:view
```

## Understanding the Workflow

### 1. Information Flow
```
External Sources (Gmail, LinkedIn) → Watcher Scripts → Vault/Inbox → Processing → Other Directories
```

### 2. Processing Steps
1. Watcher scripts monitor external sources
2. New items appear in `Vault/Inbox`
3. Inbox-processor skill categorizes items
4. Classified items move to `Needs_Action`
5. User reviews and acts on items
6. Completed items move to `Done`

### 3. Approval Process
1. Items requiring external action go to `Approvals`
2. User reviews `Approvals` directory
3. Move items to `Needs_Action` to approve
4. System executes approved actions

## Configuration

### Core Settings
Edit `config/settings.json`:

```json
{
  "vaultPath": "./vault",
  "scanInterval": {
    "gmail": 120000,  // 2 minutes in milliseconds
    "linkedin": 300000  // 5 minutes in milliseconds
  },
  "defaultCategories": ["Email", "Business", "Study", "Personal"],
  "approvalRequired": {
    "external_emails": true,
    "social_posts": true,
    "calendar_events": false
  }
}
```

## Troubleshooting

### Common Issues

**Issue**: Watcher scripts not detecting new emails
- Solution: Verify Gmail API credentials and OAuth tokens

**Issue**: Items not being processed
- Solution: Check that agent skills are running and have proper permissions

**Issue**: Slow processing
- Solution: Check system resources and consider adjusting scan intervals

### Logs
Check `logs/` directory for system logs and error information.

## Next Steps

1. Configure your external service integrations
2. Customize categories in the configuration
3. Set up scheduling for automated scanning
4. Explore advanced agent skill configurations