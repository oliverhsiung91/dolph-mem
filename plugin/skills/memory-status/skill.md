---
name: memory-status
description: Show current project memory status including task counts, log sizes, topic pages, and hygiene warnings. Use at session start to understand current state.
---

# Memory Status

Show the current state of the project memory system: task counts by status, log and progress line counts, topic page health, and any warnings.

## When to Use

- At the start of a new session to orient yourself
- When the user asks "what's the current status" or "show memory status"
- Before starting new work to understand what's in progress

## How to Run

Use the Bash tool to run the memory status command from the project root:

```bash
python scripts/memory_maintain.py status --json
```

If `scripts/memory_maintain.py` does not exist in the project root, check if the skill is installed locally at `skills/project-memory-skill/scripts/memory_maintain.py` and run:

```bash
python skills/project-memory-skill/scripts/memory_maintain.py status --repo-root . --json
```

## Output Interpretation

The JSON output contains:

- `in_progress_count` — number of active tasks
- `todo_count` / `blocked_count` / `done_count` — other task categories
- `log_line_count` — size of `memory/log.md`
- `progress_line_count` — size of `PROGRESS.md`
- `topic_count` — number of topic pages in `memory/topics/`
- `overlong_topics` — topic pages exceeding 250 lines
- `orphan_topics` — topic pages not referenced from TASKS.md or memory/index.md
- `topics_missing_next_steps` — topic pages without a "Next Steps" heading
- `recent_log_titles` — last 3 log entry titles
- `warnings` — list of hygiene warnings

Report the key metrics and any warnings to the user. If warnings exist, suggest running `/memory-lint` for details.
