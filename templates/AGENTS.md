# Project Memory Skill — `AGENTS.md` Snippet

This repository uses a file-based memory system.

## Required Read Order

Before starting non-trivial work, read:

- `TASKS.md`
- `memory/log.md` last 10-20 lines
- the topic page linked from the active task

Do not read all archive files by default.

## Working Rules

- Keep top-level memory files short
- Put long-lived knowledge in `memory/topics/*.md`
- Append session-level summaries to `memory/log.md`
- Archive history before it pollutes active context
- Prefer updating an existing topic page over creating duplicate pages

## Session Start

- Read `TASKS.md`
- Read recent entries from `memory/log.md`
- Open only the relevant topic pages

## Session End

- Update `TASKS.md`
- Append a short entry to `memory/log.md`
- If a stable conclusion was reached, update `PROGRESS.md` or `DECISIONS.md`

## Recording Observations

Use `memory_observe` to persist structured observations with YAML frontmatter:

```
memory_observe --category decision --title "Short title" --tags "tag1,tag2" --body "Key points"
```

Each observation is stored with date, category, title, tags, and status fields in `memory/log.md`.

## 3-Layer Search Workflow

When looking up past work, follow this pattern:

1. **search** — Query observations by keyword, category, date range, or tags. Returns a lightweight index with IDs.
2. **timeline** — Pick an anchor ID from search results to get chronological context around that entry (before/after depth configurable).
3. **get_observations** — Fetch full details only for the filtered IDs you care about.

This avoids loading the entire log into context and saves tokens.

## Maintenance

Use:

- `python scripts/memory_maintain.py status`
- `python scripts/memory_maintain.py lint`
- `python scripts/memory_maintain.py done --title "..." --item "..."`
- `python scripts/memory_maintain.py archive`
