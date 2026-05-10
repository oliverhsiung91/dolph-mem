---
name: memory-archive
description: Archive old log entries and completed tasks when they exceed thresholds. Use when memory files feel bloated or before starting a new phase.
---

# Memory Archive

Manually trigger archival of old memory log entries and completed task blocks. Old log entries are moved to `memory/archive/` by month. Completed tasks are moved to `memory/archive/` by quarter.

## When to Use

- When `/memory-lint` reports oversized files
- When the user asks to "clean up memory" or "archive old stuff"
- Before starting a new project phase to reset context
- At the end of a month or quarter

## How to Run

Use the Bash tool to run the memory archive command from the project root:

```bash
python scripts/memory_maintain.py archive --json
```

To force archival regardless of thresholds:

```bash
python scripts/memory_maintain.py archive --force --json
```

If `scripts/memory_maintain.py` does not exist in the project root, check if the skill is installed locally at `skills/project-memory-skill/scripts/memory_maintain.py` and run with `--repo-root .`.

## Thresholds

Archival happens automatically when:

- `memory/log.md` exceeds 200 lines
- Completed tasks in TASKS.md exceed 8 blocks

Use `--force` to archive regardless of thresholds.

## Output

- `archived` — map of archived file paths (empty if nothing needed archiving)
- `did_archive` — whether any archival occurred

Report what was archived and where the user can find old entries if needed.
