---
name: memory-done
description: Append a session summary to the memory log and optionally archive. Use at session end to record what was accomplished and what's next.
---

# Memory Done

Record a session summary in the project memory system. Appends an entry to `memory/log.md` and optionally archives old entries when thresholds are exceeded.

## When to Use

- At the end of a session to record accomplishments
- When the user says "we're done for today" or "log this session"
- After completing a significant piece of work

## Required Parameters

You MUST ask the user for:

- `--title` — a concise session summary title

You MAY also collect:

- `--item` — bullet points of what was done (repeat for multiple items)
- `--category` — log category (default: "memory")

The `--auto-archive` flag is recommended to automatically rotate old log entries.

## How to Run

Use the Bash tool to run the memory done command from the project root:

```bash
python scripts/memory_maintain.py done \
  --title "Session summary here" \
  --item "Completed task A" \
  --item "Next step: verify task B" \
  --auto-archive \
  --json
```

If `scripts/memory_maintain.py` does not exist in the project root, check if the skill is installed locally at `skills/project-memory-skill/scripts/memory_maintain.py` and run with `--repo-root .`.

## Output

Reports whether the log entry was written and whether any archival occurred:

- `logged: true` — entry was appended
- `archived` — map of any files that were archived (empty if thresholds not exceeded)

Confirm to the user that the session was logged and report any archival.
