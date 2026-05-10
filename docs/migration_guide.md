# Migration Guide

## For an Existing Repository

1. Copy these templates into the target repository
2. Merge the `AGENTS.md` or `CLAUDE.md` snippet into the project’s existing instruction file
3. Copy `scripts/memory_maintain.py` into the target repo
4. Create the `memory/` directory structure
5. Move long historical notes into `memory/archive/`
6. Convert existing long-running topics into `memory/topics/*.md`

## Minimal Adoption Path

- Start with `TASKS.md`
- Add `memory/log.md`
- Add one topic page
- Use `status` and `lint`

## Full Adoption Path

- Add `PROGRESS.md`, `DECISIONS.md`, `ERROR_LOG.md`
- Add `memory/index.md`
- Add multiple topic pages
- Use `done` and `archive`
- Optionally wire session hooks
