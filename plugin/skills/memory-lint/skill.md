---
name: memory-lint
description: Run memory hygiene checks. Detects oversized files, orphan topics, missing next steps, and task bloat. Use when memory feels disorganized or after long sessions.
---

# Memory Lint

Check the project memory system for hygiene issues: bloated task lists, oversized files, orphan topic pages, missing next steps, and other structural problems.

## When to Use

- After a long session to check if memory files have grown too large
- When the user asks "check memory health" or "lint memory"
- When `/memory-status` shows warnings
- Before archiving to decide what needs cleanup

## How to Run

Use the Bash tool to run the memory lint command from the project root:

```bash
python scripts/memory_maintain.py lint --json
```

If `scripts/memory_maintain.py` does not exist in the project root, check if the skill is installed locally at `skills/project-memory-skill/scripts/memory_maintain.py` and run:

```bash
python skills/project-memory-skill/scripts/memory_maintain.py lint --repo-root . --json
```

## Output Interpretation

Returns the same JSON structure as `/memory-status` but exits with code 1 if any warnings are found. The `warnings` list contains specific issues:

- **In Progress task count exceeds limit** — too many active tasks, consider completing or blocking some
- **PROGRESS.md line count exceeds threshold** — time to archive old progress entries
- **Overlong topic pages** — topic pages exceeding 250 lines need splitting
- **Orphan topic pages** — topics not linked from TASKS.md or index, consider integrating or removing
- **Topic pages missing Next Steps** — add actionable next steps to topic pages

Report all warnings and suggest specific fixes. If no warnings, confirm the memory system is healthy.
