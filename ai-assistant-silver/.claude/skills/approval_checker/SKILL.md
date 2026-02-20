
---

## ✅ Skill 4 — `approval_checker.md`

```md
# Skill: approval-checker

## Purpose
Ensure sensitive or external actions are executed only after explicit human approval.

## When to Use
- Before sending emails
- Before posting on LinkedIn
- Before any MCP or external API action

## Behavior
- Determine whether an action requires approval
- Generate approval request files in `vault/Approvals/`
- Pause execution until approval is granted
- Validate approval before allowing execution

## Inputs
- Planned action
- Risk level (Low / Medium / High)

## Outputs
- Approval request file
- Approval status (Pending / Approved / Rejected)

## Approval Rules
- Approval is granted ONLY if the file contains the word `APPROVED`
- AI must never bypass approval checks
- Rejected actions must be revised or abandoned

## Example Approval File
```md
# Approval Request

Action: Post LinkedIn business update  
Risk: High  

To approve this action, write:  
APPROVED
