# Skill: plan-generator

## Purpose
Create structured, human-readable plans (`Plan.md`) for tasks, goals, or multi-step actions identified by the AI assistant.

## When to Use
- When a task requires multiple steps
- When long-running or scheduled work is detected
- When external actions or approvals are involved

## Behavior
- Generate a clear goal statement
- Break work into ordered, actionable steps
- Assign status to each step (Pending / In Progress / Completed)
- Save plans to `vault/Plans/`
- Update plan progress as steps are completed

## Inputs
- Task description or Item
- Optional constraints (deadline, priority)

## Outputs
- A new `Plan.md` file
- Plan metadata (created date, status, related items)

## Constraints
- Plans must be readable by humans
- No steps may be skipped
- No external actions executed directly

## Example Output (Plan.md)
```md
# Plan: Follow up with recruiter

## Goal
Send a professional follow-up email to recruiter.

## Steps
- [ ] Draft follow-up email
- [ ] Request human approval
- [ ] Send email via Gmail MCP
- [ ] Mark task as completed
