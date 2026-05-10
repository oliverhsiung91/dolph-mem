---
name: memory-next
description: Suggest the next task to focus on based on current task state and priorities. Use when starting a new session or when unsure what to work on next.
---

# Memory Next

Analyze the current task list and suggest the next task to focus on. Returns the first actionable task from the "In Progress" section, or from "Todo" if nothing is in progress.

## When to Use

- At the start of a new session to decide what to work on
- When the user asks "what should I work on next" or "what's next"
- After completing a task to find the next one

## How to Run

If the MCP server `project-memory` is available, use the `memory_next` tool:

```
memory_next()
```

Otherwise, use the Bash tool to run:

```bash
python scripts/memory_maintain.py --repo-root . next --json
```

If `scripts/memory_maintain.py` does not exist in the project root, run:

```bash
python skills/project-memory-skill/scripts/memory_maintain.py --repo-root . next --json
```

## Output

Returns a JSON object with:

- `recommended_task` — the task title
- `section` — which section it comes from ("In Progress" or "Todo")
- `reason` — why this task was recommended
- `description` — first non-checkbox line from the task block

Present the recommended task to the user with its context. Also check memory status for any warnings.
