# Data Model: Silver-tier AI Assistant

## Core Entities

### Item
**Description**: Base entity representing any piece of information in the system
**Fields**:
- id: Unique identifier for the item
- type: Category (Email, Business, Study, Personal)
- source: Origin of the item (Gmail, LinkedIn, Manual Input)
- status: Current state (Inbox, Needs_Action, Processing, Awaiting_Approval, Done)
- priority: Urgency level (Low, Medium, High, Critical)
- created_at: Timestamp of creation
- updated_at: Timestamp of last update
- content: Main content of the item
- metadata: Additional structured data

### Plan
**Description**: Represents a planned sequence of actions or goals
**Fields**:
- id: Unique identifier for the plan
- title: Brief description of the plan
- description: Detailed explanation of the plan
- status: Current status (Draft, Active, Paused, Completed, Cancelled)
- steps: Array of ordered steps to complete the plan
- created_by: Who initiated the plan (AI, User)
- created_at: Timestamp of creation
- updated_at: Timestamp of last update
- progress: Percentage of completion

### ApprovalRequest
**Description**: Represents an item requiring human approval before external action
**Fields**:
- id: Unique identifier for the approval request
- item_id: Reference to the associated item
- action_type: Type of action requiring approval (Send_Email, Post_LinkedIn, etc.)
- request_details: Details about what will be executed
- requested_at: Timestamp when approval was requested
- approved_at: Timestamp when approved (null if pending/rejected)
- approved_by: User who approved (null if pending/rejected)
- status: Current status (Pending, Approved, Rejected)

### UserAction
**Description**: Represents actions taken by the user in the system
**Fields**:
- id: Unique identifier for the action
- user_id: Identifier for the user
- action_type: Type of action (Approve, Reject, Create_Plan, Update_Item)
- target_id: ID of the item being acted upon
- timestamp: When the action occurred
- details: Additional information about the action

## Relationships

### Item -> Plan
- An item can be associated with zero or one plan
- A plan can be associated with multiple items (as steps or references)

### Item -> ApprovalRequest
- An item can have zero or one approval request (when requiring external action)
- An approval request always corresponds to exactly one item

### Plan -> Item
- A plan can generate multiple items as part of its execution
- Items created by a plan reference the plan via metadata

## State Transitions

### Item Status Transitions
- Inbox → Needs_Action (when processed by inbox-processor)
- Inbox → Done (for items that require no further action)
- Needs_Action → Processing (when picked up by an agent)
- Processing → Awaiting_Approval (when external action needed)
- Awaiting_Approval → Processing (after approval received)
- Processing → Done (when task completed)

### Plan Status Transitions
- Draft → Active (when user approves the plan)
- Active → Paused (when paused by user or system)
- Paused → Active (when resumed)
- Active → Completed (when all steps finished)
- Active → Cancelled (when cancelled by user)

## Validation Rules

### Item Validation
- Type must be one of: Email, Business, Study, Personal
- Status must be one of the defined statuses
- Content cannot be empty unless the item is a system-generated placeholder
- Priority must be set for all items

### Plan Validation
- Title must be provided
- Steps array cannot be empty when status is Active
- Progress percentage must be between 0 and 100

### ApprovalRequest Validation
- Status must be one of: Pending, Approved, Rejected
- Cannot approve an already approved or rejected request
- Action type must correspond to valid external actions

## File Storage Patterns

### Directory Structure Mapping
- Items in "Inbox" status → vault/Inbox/
- Items in "Needs_Action" status → vault/Needs_Action/
- Items in "Done" status → vault/Done/
- Plan entities → vault/Plans/
- Approval requests → vault/Approvals/

### File Naming Convention
- `{id}_{title_slug}.md` for markdown content files
- `{id}_metadata.json` for structured metadata
- `dashboard.md` for aggregated status view

## Indexing Strategy

### Primary Indexes
- By status (for workflow processing)
- By type (for categorization)
- By source (for origin tracking)

### Secondary Indexes
- By priority (for sorting)
- By creation date (for chronological processing)
- By associated plan (for plan-related queries)