# `project-memory-skill` v0.1.0

Initial public release of a file-based project memory system for long-running coding work.

This release focuses on a simple but durable structure that works across both `Codex` and `Claude Code` style workflows.

## Highlights

- Adds a Markdown-native project memory architecture
- Keeps active context short while preserving long-term knowledge
- Introduces a daily/session source layer plus topic-based compiled knowledge
- Ships a maintenance CLI for status, lint, logging, and archive workflows
- Includes Codex-native skill adaptor and slash-style command router

## What’s Included

### Memory Architecture

- `TASKS.md` for active work
- `PROGRESS.md` for recent stable outcomes
- `memory/daily/` for raw daily/session source entries
- `memory/log.md` for light chronological indexing
- `memory/topics/*.md` for long-term topic knowledge
- `memory/archive/` for historical snapshots and overflow

### Tooling

- `scripts/memory_maintain.py`
  - `status`
  - `lint`
  - `done`
  - `archive`
  - `next`
- `tools/slash.py`
  - `/memory-status`
  - `/memory-lint`
  - `/memory-done`
  - `/memory-archive`
  - `/memory-next`

### Packaging

- reusable templates
- migration guide
- compatibility notes for Codex and Claude Code
- installer script
- package/export script
- example repo layout

### Codex Integration

- `.agents/skills/project-memory-skill/SKILL.md`
- resource pointers for Codex-native skill discovery

## Design Goals

- reduce context bloat
- improve resumability across sessions
- preserve durable project knowledge without requiring a vector database
- separate raw session history from compiled project knowledge
- stay local-first and easy to inspect in Git

## Recommended Usage

### Session Start

```bash
python scripts/memory_maintain.py status
```

### Session End

```bash
python scripts/memory_maintain.py done \
  --title "Finish task" \
  --item "Completed X" \
  --item "Next step Y" \
  --auto-archive
```

### Slash-Style Interface

```bash
python tools/slash.py /memory-status --json
python tools/slash.py /memory-next --json
```

## Validation

Validated with:

- regression tests for `memory_maintain.py`
- regression tests for slash routing
- installer smoke test
- package/export smoke test
- example repo status/lint smoke test

## License

Released under the `MIT` License.

## Notes

This release provides a stable `v0.1.0` base. Future improvements can extend:

- tighter Codex-native skill integration
- optional wrappers or hooks for session start/end
- stronger archive and compile workflows
