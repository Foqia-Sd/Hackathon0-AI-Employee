
---

## ✅ Skill 5 — `dashboard_updater.md`

```md
# Skill: dashboard-updater

## Purpose
Maintain a live, human-readable dashboard summarizing the AI assistant’s current state.

## When to Use
- After processing Inbox items
- After plan updates
- After approvals or external actions
- On scheduled intervals

## Behavior
- Scan vault folders (Inbox, Needs_Action, Done, Plans, Approvals)
- Count items and summarize status
- Update `Dashboard.md`
- Reflect system health and pending work

## Inputs
- Vault directory state
- Plan and approval metadata

## Outputs
- Updated `Dashboard.md`

## Dashboard Sections
- Inbox status
- Items needing action
- Active plans
- Pending approvals
- Recently completed tasks

## Constraints
- Dashboard must never delete data
- Always regenerate from source of truth (vault)
- Human-readable, no raw logs
