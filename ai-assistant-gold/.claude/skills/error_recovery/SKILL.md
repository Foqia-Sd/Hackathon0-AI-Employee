---
name: error_recovery
description: Wrap any skill execution with retry logic, fallback strategies, and graceful degradation. Automatically logs failures to vault/Needs_Action/ for human review.
---

# Error Recovery Skill

## Purpose
Make all skill executions resilient. Wraps function calls with retry logic, exponential backoff, fallback functions, and graceful degradation.

## When to Use
- Wrapping any external API call (social media, Odoo, email)
- Any operation that might fail due to network issues
- When you want automatic retry without crashing the system
- When you need graceful degradation (return a default instead of failing)

## Usage Patterns

### Pattern 1: Retry with Backoff
```python
from skills.error_recovery_skill import ErrorRecoverySkill
recovery = ErrorRecoverySkill(vault_manager)

success, result = recovery.execute_with_recovery(
    func=my_api_call,
    args=(arg1, arg2),
    skill_name="my_api_call",
    max_retries=3,
)
```

### Pattern 2: Retry with Fallback
```python
success, result = recovery.execute_with_recovery(
    func=primary_function,
    skill_name="primary",
    max_retries=2,
    fallback=backup_function,  # Called if all retries fail
)
```

### Pattern 3: Graceful Degradation
```python
# Returns default_value instead of raising on failure
result = recovery.execute_gracefully(
    func=get_social_stats,
    skill_name="social_stats",
    default_value={"followers": 0, "posts": 0},
)
```

## Configuration
```json
{
  "max_retries": 3,
  "retry_delay_seconds": 2,
  "backoff_factor": 2.0
}
```

With `backoff_factor=2.0` and `retry_delay_seconds=2`:
- Attempt 1: immediate
- Attempt 2: wait 2s
- Attempt 3: wait 4s
- Attempt 4: wait 8s

## On Final Failure
1. Logs error to `vault/Audit_Logs/audit.jsonl`
2. Creates `vault/Needs_Action/error_<skill>_<timestamp>.md`
3. Returns `(False, None)` — never raises

## Error Report
```python
report = recovery.generate_error_report()
print(report)  # Markdown summary of all errors this session
```
