# Compatibility

## Codex / Codex CLI

- Primary instruction file: `AGENTS.md`
- Best durable project context: repository-local Markdown files
- This skill fits Codex well because it uses explicit task files and topic pages
- Codex-native skill adaptor can also be exposed through `.agents/skills/project-memory-skill/SKILL.md`

## Claude Code

- Primary instruction file: `CLAUDE.md`
- Optional hook model can call maintenance commands automatically
- This skill fits Claude well because it separates raw chronology (`memory/log.md`) from curated knowledge (`memory/topics/*.md`)

## Important Difference

- Codex has agent guidance via `AGENTS.md`
- Claude often benefits from hook-based automation around sessions

To support both, this skill keeps:

- shared file structure
- shared CLI
- separate instruction snippets

## Recommendation

- Use the same memory files for both agents
- Keep both `AGENTS.md` and `CLAUDE.md` in projects that need dual-agent support
- Point both files to the same `TASKS.md`, `PROGRESS.md`, and `memory/` structure
- For Codex-native discovery, keep a thin adaptor in `.agents/skills/` that points to the richer reusable package
