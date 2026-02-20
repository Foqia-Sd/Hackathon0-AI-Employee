# Feature Specification: Silver-tier Functional AI Assistant

**Feature Branch**: `1-silver-ai`
**Created**: 2026-01-19
**Status**: Draft
**Input**: User description: "Specify a Silver-tier functional AI assistant with the following requirements: Functional requirements: - Maintain a vault with Inbox, Needs_Action, Done, Plans, Approvals, and Dashboard.md - Monitor multiple sources using watcher scripts (Gmail and LinkedIn) - Automatically process incoming items using an inbox-processor skill - Classify tasks by type (Email, Business, Study, Personal) - Generate visible Plan.md files that describe goals, steps, and status - Draft LinkedIn business posts for sales generation - Require human approval before sending emails or posting externally - Execute at least one real external action using an MCP server (Gmail) - Support basic scheduling via cron or OS task scheduler - Ensure all intelligence is implemented via Agent Skills and Agents Non-functional requirements: - File-based memory using markdown files - Human-readable plans and approvals - Safe-by-default behavior"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Manage AI Assistant Vault (Priority: P1)

The user interacts with the AI assistant through a file-based vault system containing Inbox, Needs_Action, Done, Plans, Approvals, and Dashboard.md. The user places items in the Inbox and receives organized, processed information in other folders.

**Why this priority**: This is the foundational user interface for the entire system. Without a properly functioning vault, no other functionality can be accessed.

**Independent Test**: Can be fully tested by placing sample files in the Inbox folder and verifying they appear in the appropriate output folders (Needs_Action, Done, etc.) with proper categorization and status tracking.

**Acceptance Scenarios**:

1. **Given** user has placed items in the Inbox folder, **When** the AI assistant processes the vault, **Then** items appear in appropriate categorized folders with proper status tracking.

2. **Given** user has items requiring action in the Needs_Action folder, **When** user reviews the Dashboard.md, **Then** they see a clear summary of pending tasks and their priorities.

---
### User Story 2 - Process Incoming Information (Priority: P1)

The user receives information from multiple sources (Gmail, LinkedIn) which is automatically classified and processed by the AI assistant into actionable items stored in the vault.

**Why this priority**: This is the core value proposition - automatically processing external information into organized, actionable tasks for the user.

**Independent Test**: Can be fully tested by simulating Gmail and LinkedIn inputs and verifying they are properly classified into Email, Business, Study, or Personal categories in the vault.

**Acceptance Scenarios**:

1. **Given** a new email arrives in Gmail, **When** the watcher script detects it, **Then** the inbox-processor skill categorizes it and stores it appropriately in the vault.

2. **Given** a LinkedIn message or notification arrives, **When** the watcher script detects it, **Then** the inbox-processor skill categorizes it as Business or Personal and stores it in the vault.

---
### User Story 3 - Generate and Execute Business Content (Priority: P2)

The user leverages the AI assistant to draft LinkedIn business posts for sales generation, with human approval required before publication.

**Why this priority**: This delivers direct business value by automating content creation while maintaining human oversight for quality and brand safety.

**Independent Test**: Can be fully tested by having the AI draft LinkedIn posts and requiring human approval before they are sent externally.

**Acceptance Scenarios**:

1. **Given** user needs business content for LinkedIn, **When** they request a post through the system, **Then** the AI drafts a post and places it in the Approvals folder for human review.

2. **Given** a LinkedIn post draft exists in the Approvals folder, **When** user approves it, **Then** the system executes the external action to post it to LinkedIn.

---
### User Story 4 - Schedule and Execute External Actions (Priority: P2)

The user sets up scheduled tasks that execute external actions (such as sending emails) through MCP servers, with human approval required for sensitive operations.

**Why this priority**: This enables automation while maintaining control and safety for external communications.

**Independent Test**: Can be fully tested by scheduling a task and verifying it executes the external action via MCP server with proper human approval workflow.

**Acceptance Scenarios**:

1. **Given** a scheduled task exists, **When** the scheduled time arrives, **Then** the system processes the task according to cron/OS scheduler configuration.

2. **Given** an email needs to be sent externally, **When** the system prepares to send it, **Then** it requires human approval before executing the Gmail MCP action.

---
### User Story 5 - Maintain Human-Readable Documentation (Priority: P3)

The user can easily understand and verify all AI actions through human-readable Plan.md files that describe goals, steps, and status.

**Why this priority**: This ensures transparency and trust in the AI system by making all decisions and plans visible to humans.

**Independent Test**: Can be fully tested by reviewing Plan.md files and verifying they clearly document the AI's goals, steps, and current status.

**Acceptance Scenarios**:

1. **Given** the AI has made a decision, **When** the user checks Plan.md, **Then** they see clear documentation of the decision and its rationale.

2. **Given** the AI is working on a multi-step task, **When** the user checks Plan.md, **Then** they see the current status of each step.

---

### Edge Cases

- What happens when the MCP server is unavailable for external actions?
- How does the system handle conflicting information from multiple sources?
- What occurs when the vault reaches storage capacity limits?
- How does the system behave when human approval is required but unavailable for extended periods?
- What happens when LinkedIn/Gmail APIs return unexpected responses or rate limiting?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST maintain a file-based vault with Inbox, Needs_Action, Done, Plans, Approvals, and Dashboard.md directories
- **FR-002**: System MUST monitor Gmail and LinkedIn using watcher scripts to detect new information
- **FR-003**: System MUST automatically process incoming items using an inbox-processor skill
- **FR-004**: System MUST classify tasks by type (Email, Business, Study, Personal)
- **FR-005**: System MUST generate visible Plan.md files that describe goals, steps, and status
- **FR-006**: System MUST draft LinkedIn business posts for sales generation
- **FR-007**: System MUST require human approval before sending emails or posting externally
- **FR-008**: System MUST execute at least one real external action using an MCP server (Gmail)
- **FR-009**: System MUST support basic scheduling via cron or OS task scheduler
- **FR-010**: System MUST implement all intelligence via Agent Skills and Agents
- **FR-011**: System MUST store all memory in markdown files within the vault
- **FR-012**: System MUST present all plans and approvals in human-readable format
- **FR-013**: System MUST implement safe-by-default behavior with conservative actions
- **FR-014**: System MUST maintain clear audit trails of all AI decisions and actions
- **FR-015**: System MUST provide clear status indicators for ongoing tasks and processes

### Key Entities

- **Vault**: The central file-based storage system containing all organized information, including Inbox, Needs_Action, Done, Plans, Approvals, and Dashboard.md
- **Watcher Scripts**: Passive monitoring components that observe Gmail and LinkedIn for new information without performing reasoning
- **Inbox-Processor Skill**: The core AI skill responsible for processing incoming items and categorizing them appropriately
- **Task Classification**: Categorized items (Email, Business, Study, Personal) that determine how the system handles each item
- **Plan.md**: Human-readable documentation files that describe goals, steps, and status of ongoing tasks
- **Approval Workflow**: Process requiring human consent before executing external actions
- **MCP Server**: External service connection (specifically Gmail) for executing real-world actions
- **Scheduler**: System component managing timed tasks using cron or OS task scheduler

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can interact with the AI assistant through the vault system with 95% of actions resulting in properly categorized and processed items
- **SC-002**: The system successfully monitors Gmail and LinkedIn with 99% uptime and processes 100% of incoming items within 5 minutes of arrival
- **SC-003**: At least 80% of LinkedIn business posts drafted by the AI receive human approval and result in measurable engagement
- **SC-004**: The system executes external actions via MCP server with 99% reliability while maintaining required human approval workflows
- **SC-005**: All AI decisions and plans are documented in human-readable format with 100% transparency in Plan.md files
- **SC-006**: The safe-by-default behavior prevents 100% of unauthorized external actions without explicit human approval