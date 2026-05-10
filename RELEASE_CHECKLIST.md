# Release Checklist

- Confirm templates are generic and project-agnostic
- Confirm no proprietary repo details remain
- Copy or vendor the final `memory_maintain.py` implementation into this skill package
- Confirm `LICENSE` is included in the publish target
- Add example screenshots or usage transcript if desired
- Test in a clean sample repo with:
  - Codex + `AGENTS.md`
  - Claude Code + `CLAUDE.md`
- Decide whether to publish as:
  - a standalone repo
  - a folder copied into another repo
