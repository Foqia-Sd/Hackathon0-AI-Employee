# Skill: task-classifier

## Purpose
Classify incoming items into categories and assign priority.

## When to Use
After inbox-processor extracts raw content.

## Behavior
- Analyze item content
- Assign category: Email | Business | Study | Personal
- Assign priority: Low | Medium | High
- Decide vault routing

## Inputs
- Item (content, metadata)

## Outputs
- Updated Item with category and priority

## Constraints
- No external API calls
- Deterministic logic only
