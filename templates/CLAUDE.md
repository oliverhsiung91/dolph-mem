# Project Memory Skill — `CLAUDE.md` Snippet

This project uses a local Markdown memory system.

## Read This First

For non-trivial work, read in this order:

1. `TASKS.md`
2. last 10-20 lines of `memory/log.md`
3. the relevant topic page in `memory/topics/`

Avoid loading archive files unless explicitly needed.

## Memory Policy

- `TASKS.md` is the active work index
- `PROGRESS.md` is a short recent-results summary
- `memory/index.md` is the topic catalog
- `memory/log.md` is append-only chronological history
- `memory/topics/*.md` contains durable project knowledge
- `memory/archive/` stores old logs and historical snapshots

## Session Protocol

### Start

- Check active tasks
- Check recent memory log entries
- Focus on one main task whenever possible

### End

- Update the active task state
- Append a compact log entry
- Write durable conclusions back into a topic page

## Suggested Commands

```bash
python scripts/memory_maintain.py status
python scripts/memory_maintain.py lint
python scripts/memory_maintain.py done --title "Session summary" --item "What changed"
```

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

## Optional Hook Integration

If local Claude hooks are configured, call:

- `memory_maintain.py status` at session start
- `memory_maintain.py done --auto-archive` at session end
