---
name: inbox-processor
description: Reads files from the vault Inbox and routes them to Needs_Action or Done based on whether action is required.
---

# Inbox Processor

## Purpose
This skill processes files placed in the vault Inbox and decides whether they require user action.

## Instructions

When invoked:

1. Read all files in `vault/Inbox`
2. For each file:
   - Analyze the content carefully
   - Decide if it implies a task, follow-up, reminder, obligation, or deadline
3. If action is required:
   - Move the file to `vault/Needs_Action`
4. If no action is required:
   - Move the file to `vault/Done`
5. Clearly log:
   - File name
   - Decision (Needs_Action or Done)
   - One-sentence reasoning

## Constraints

- Do not invent tasks not present in the file
- Do not modify file content
- Only move files, do not delete them

## Output

- Files are moved to the correct vault folder
- Decisions are recorded in logs
