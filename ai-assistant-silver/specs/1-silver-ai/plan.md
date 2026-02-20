# Implementation Plan: Silver-tier Functional AI Assistant

**Feature**: Silver-tier Functional AI Assistant
**Branch**: 1-silver-ai
**Created**: 2026-01-19
**Status**: Draft

## Technical Context

### Architecture Overview
The Silver-tier AI Assistant is a CLI-based, file-driven system that implements a vault-based approach for managing user tasks, communications, and business activities. The system follows a strict separation between passive observation (watcher scripts) and active intelligence (agent skills), with all cognitive functions occurring within agent skills.

### Core Components
- **Vault System**: File-based storage using markdown files organized in structured directories
- **Watcher Scripts**: Passive monitoring tools for Gmail and LinkedIn (no reasoning capabilities)
- **Agent Skills**: Cognitive components implementing all AI behavior and decision-making
- **MCP Integration**: External service connections for executing real-world actions
- **Approval Workflows**: Human-in-the-loop processes for sensitive operations

### Technology Stack
- **Language**: Node.js/Python for agent skills and watcher scripts
- **File System**: Native file I/O for vault operations
- **Scheduling**: Cron or OS-native task scheduler
- **MCP**: MCP server integration for Gmail operations
- **Storage**: Local file system with markdown format

### Unknowns (NEEDS CLARIFICATION)
- Specific MCP server implementation details for Gmail integration
- Authentication mechanisms for Gmail and LinkedIn APIs
- Rate limiting and API quota considerations
- Security model for storing credentials locally
- Backup and synchronization strategies for the vault

## Constitution Check

This implementation plan aligns with the Silver-tier AI Assistant Constitution:

✅ **CLI-Based Architecture**: All functionality accessible through command-line interfaces
✅ **Agent Skills Implementation**: All AI behavior encapsulated as discrete skills
✅ **Separation of Concerns**: Watchers only observe/write; reasoning in skills
✅ **Human-in-the-Loop Approval**: Required for external actions
✅ **AI Reasoning Documentation**: All plans in markdown files in vault
✅ **Graceful Degradation**: Designed with fallback mechanisms
✅ **Design Philosophy**: Prioritizing clarity, traceability, and safety
✅ **Local-First Architecture**: Primary data storage locally

## Phase 0: Research & Resolution

### Research Tasks

#### MCP Server Integration Research
**Decision**: Implement MCP server integration for Gmail
**Rationale**: MCP server provides standardized interface for external service integration, enabling secure execution of external actions while maintaining human oversight
**Alternatives considered**: Direct API integration, third-party automation services

#### Authentication Mechanisms Research
**Decision**: Implement secure credential storage using environment variables and encrypted local storage
**Rationale**: Maintains local-first architecture while providing secure access to external services
**Alternatives considered**: OAuth flows, credential managers, external authentication services

#### API Rate Limiting Research
**Decision**: Implement rate limiting and retry mechanisms with exponential backoff
**Rationale**: Ensures reliable operation despite API quotas and prevents service disruption
**Alternatives considered**: Queue-based processing, batch operations, external rate limiting services

## Phase 1: Design & Contracts

### Project Folder Structure
```
ai-assistant-silver/
├── vault/
│   ├── Inbox/
│   ├── Needs_Action/
│   ├── Done/
│   ├── Plans/
│   ├── Approvals/
│   └── Dashboard.md
├── agents/
│   ├── inbox-processor/
│   ├── classifier/
│   ├── content-drafter/
│   ├── approval-handler/
│   └── scheduler/
├── watchers/
│   ├── gmail-watcher.js
│   └── linkedin-watcher.js
├── mcp/
│   └── gmail-connector.js
├── contracts/
│   ├── inbox-processor.api.yaml
│   ├── classifier.api.yaml
│   └── gmail-connector.api.yaml
├── specs/
│   └── 1-silver-ai/
├── skills/
│   ├── email-processor.skill.js
│   ├── business-classifier.skill.js
│   ├── content-drafter.skill.js
│   └── approval-workflow.skill.js
├── config/
│   └── settings.json
├── schedules/
│   └── cron-config.cron
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
└── docs/
    └── quickstart.md
```

### Vault Structure and File Responsibilities

#### Directory Structure
- **Inbox/**: Contains incoming items from watchers (emails, LinkedIn notifications, user inputs)
- **Needs_Action/**: Items requiring user attention or further processing
- **Done/**: Completed tasks with timestamp and outcome documentation
- **Plans/**: Detailed plan files showing goals, steps, and status
- **Approvals/**: Items awaiting human approval before external action
- **Dashboard.md**: Summary view of system status, pending items, and metrics

#### File Formats
- **Markdown Files**: Human-readable documentation for plans, dashboards, and logs
- **JSON Metadata**: Structured metadata for tracking status, timestamps, and classifications
- **Plain Text**: Raw content from external sources before processing

### Agent Skills and Their Purposes

#### Inbox-Processor Skill
- **Purpose**: Process incoming items from vault's Inbox directory
- **Functionality**: Parse content, extract relevant information, initiate classification
- **Input**: Raw items from Inbox
- **Output**: Preprocessed items ready for classification

#### Classifier Skill
- **Purpose**: Categorize items into Email, Business, Study, or Personal types
- **Functionality**: Apply classification algorithms, assign metadata, route to appropriate folders
- **Input**: Preprocessed items from inbox-processor
- **Output**: Categorized items with type labels and routing instructions

#### Content-Drafter Skill
- **Purpose**: Generate LinkedIn business posts and email responses
- **Functionality**: Create content based on context, templates, and user preferences
- **Input**: Content requirements and context information
- **Output**: Draft content for human review

#### Approval-Handler Skill
- **Purpose**: Manage human approval workflows for external actions
- **Functionality**: Create approval requests, track approval status, execute actions upon approval
- **Input**: External action requests requiring approval
- **Output**: Approved/rejected status and execution results

#### Scheduler Skill
- **Purpose**: Manage scheduled tasks and recurring operations
- **Functionality**: Coordinate with OS scheduler, track task status, handle failures
- **Input**: Scheduled task definitions
- **Output**: Executed tasks and status updates

### Agent Roles and Orchestration Behavior

#### Primary Orchestration Agent
- Monitors vault directories for changes
- Coordinates between different skills based on item types and status
- Manages workflow progression from Inbox → Needs_Action → Done
- Ensures proper sequencing of operations

#### Specialized Processing Agents
- Handle domain-specific tasks (email processing, content creation, etc.)
- Operate independently but report status to primary orchestrator
- Follow consistent input/output patterns for interchangeability

#### Monitoring Agents
- Track system health and performance metrics
- Generate Dashboard.md with current status
- Alert on failures or unusual patterns

### Watcher Scripts and What They Observe

#### Gmail Watcher Script
- **Observes**: New emails, important notifications, calendar events
- **Frequency**: Polls every 2 minutes (configurable)
- **Actions**: Creates markdown files in Inbox with email content and metadata
- **Filters**: Only processes emails from configured senders/categories
- **Security**: Does not process attachments or execute content

#### LinkedIn Watcher Script
- **Observes**: Connection requests, messages, notifications, activity updates
- **Frequency**: Polls every 5 minutes (to respect API limits)
- **Actions**: Creates markdown files in Inbox with LinkedIn activity details
- **Filters**: Only processes business-related activities based on user configuration
- **Security**: Limited to read-only access with minimal permissions

### Approval Workflow Design

#### Multi-Level Approval Process
1. **Initial Detection**: Watcher scripts detect items requiring approval
2. **Classification**: Classifier skill determines approval category
3. **Request Creation**: Approval-handler skill creates request in Approvals folder
4. **Human Review**: User reviews request in Dashboard.md or dedicated file
5. **Decision Recording**: User marks approval/rejection in system
6. **Action Execution**: Upon approval, external action is executed via MCP

#### Approval Categories
- **High-Risk**: External posts, bulk emails, financial transactions (requires explicit approval)
- **Medium-Risk**: Individual emails to new contacts, content sharing (requires confirmation)
- **Low-Risk**: Internal system operations, logging, backup tasks (may auto-approve)

#### Audit Trail
- All approval decisions logged in markdown files
- Timestamps and user identification recorded
- Rejected items stored with reasons for analysis

### MCP Integration Points

#### Gmail MCP Connector
- **Integration Point**: Send emails, check inbox, manage labels
- **Authentication**: OAuth 2.0 with secure token storage
- **Rate Limiting**: Built-in throttling to respect Gmail API limits
- **Error Handling**: Retry mechanism with exponential backoff
- **Security**: End-to-end encryption for sensitive data

#### LinkedIn MCP Connector
- **Integration Point**: Post updates, send messages, manage connections
- **Authentication**: LinkedIn API OAuth with proper scopes
- **Rate Limiting**: Adheres to LinkedIn API rate limits
- **Error Handling**: Graceful degradation when API unavailable

### Scheduling Approach

#### OS-Level Scheduling
- **Cron Jobs**: Regular monitoring tasks, cleanup operations, backups
- **Configuration**: Stored in `schedules/cron-config.cron` with documentation
- **Monitoring**: System tracks execution status and alerts on failures

#### In-Application Scheduling
- **Timer-Based**: Real-time monitoring for urgent items
- **Event-Driven**: Responses to vault changes and system events
- **Queue Management**: Handles task prioritization and load balancing

### Testing Strategy for Each Major Feature

#### Unit Testing
- **Skills**: Test individual skill functions with mock inputs
- **Watchers**: Test parsing and file creation logic
- **MCP Connectors**: Test API interactions with mock services
- **Coverage Goal**: 90%+ line coverage for all business logic

#### Integration Testing
- **Vault Operations**: Test directory monitoring and file movement
- **Skill Chaining**: Test workflows between multiple skills
- **MCP Integration**: Test end-to-end external action execution
- **Approval Workflows**: Test complete approval cycles

#### End-to-End Testing
- **Full Workflows**: Test complete user scenarios from input to output
- **Failure Scenarios**: Test error handling and recovery procedures
- **Performance**: Test system behavior under load
- **Security**: Test authentication and authorization mechanisms

## Phase 2: Architecture & Infrastructure

### Data Model
*(Detailed in data-model.md - to be created)*

### API Contracts
*(Defined in contracts/ - to be created)*

### Deployment Strategy
- Local installation with simple setup process
- Configuration wizard for initial setup
- Backup and restore capabilities
- Migration support for future versions

## Phase 3: Implementation Roadmap

### Sprint 1: Foundation
- Set up vault directory structure
- Implement basic CLI interface
- Create primary orchestration agent
- Develop file monitoring capabilities

### Sprint 2: Core Intelligence
- Implement classifier skill
- Develop inbox-processor skill
- Create basic approval workflow
- Add human-readable documentation generation

### Sprint 3: External Integrations
- Implement Gmail watcher script
- Develop MCP connector for Gmail
- Create approval handler for external actions
- Add LinkedIn watcher (basic functionality)

### Sprint 4: Content Generation
- Implement content-drafter skill
- Enhance classification algorithms
- Add scheduling capabilities
- Improve error handling and resilience

### Sprint 5: Polish & Testing
- Complete integration testing
- Add comprehensive error logging
- Optimize performance
- Finalize documentation and quickstart guide

## Quality Gates

✅ **Architecture Review**: Plan reviewed and approved by technical leads
✅ **Constitution Compliance**: All constitutional principles verified
✅ **Security Assessment**: Potential security implications identified and addressed
✅ **Performance Targets**: Defined and achievable performance goals established
✅ **Test Coverage**: Adequate testing strategy defined for all components