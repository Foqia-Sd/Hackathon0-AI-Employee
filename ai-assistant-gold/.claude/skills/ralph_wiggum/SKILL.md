---
name: ralph_wiggum
description: Autonomous multi-step task completion loop. Breaks a high-level goal into steps, executes them sequentially, observes results, reflects, and repeats until done or human approval is needed.
---

# Ralph Wiggum Autonomous Loop Skill

## Purpose
Run autonomous multi-step tasks without constant human intervention. Named after Ralph Wiggum's enthusiastic "I'm helping!" spirit.

## When to Use
- User gives a high-level goal that requires multiple steps
- Automating a workflow end-to-end (e.g., "draft and post a LinkedIn update about our weekly progress")
- Running a sequence of skills in order with error handling
- Any task that requires Plan → Execute → Observe → Reflect

## The Loop Cycle
```
PLAN → EXECUTE → OBSERVE → REFLECT → REPEAT
         ↑                              |
         └──────────────────────────────┘
              (until done or approval needed)
```

## Usage
```python
from skills.ralph_wiggum_loop import RalphWiggumLoop
loop = RalphWiggumLoop(vault_manager, config)
state = loop.run(
    goal="Draft and post a LinkedIn update about our weekly progress",
    max_iterations=10
)
print(f"Status: {state.status}")
print(f"Completed: {len(state.completed_steps)}/{len(state.plan)} steps")
```

### Or via CLI
```bash
python cli_orchestrator.py --ralph-loop "Draft and post a LinkedIn update about our weekly progress"
```

## Built-in Skills Available in the Loop
| Skill Name | What it Does |
|------------|-------------|
| `post_social` | Posts to all social media platforms |
| `generate_plan` | Creates a Plan.md in the vault |
| `run_audit` | Runs the weekly audit |
| `generate_briefing` | Creates the CEO briefing |
| `request_approval` | Pauses and writes approval request |
| `log_observation` | Logs a note to the loop state |

## Approval Gating
When a step requires human approval, the loop:
1. Writes an `.approval_request` file to `vault/Approvals/`
2. Pauses execution
3. Resumes when you create a matching `.approval` file

## Output
- Loop logs: `vault/Plans/RalphLoops/ralph_loop_<timestamp>.md`
- JSON state: `vault/Plans/RalphLoops/ralph_loop_<timestamp>.json`

## Safety
- Max iterations cap (default: 10) prevents infinite loops
- All steps logged to audit trail
- Errors trigger graceful stop, not crash
