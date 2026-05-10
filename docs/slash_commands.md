# Slash Commands

This skill includes a slash-style adapter layer on top of `memory_maintain.py`.

## Supported Commands

- `/memory-status`
- `/memory-lint`
- `/memory-done`
- `/memory-archive`
- `/memory-next`

## Local Usage

```bash
python tools/slash.py /memory-status --json
python tools/slash.py /memory-lint --json
python tools/slash.py /memory-next --json
python tools/slash.py /memory-done --title "Finish X" --item "Completed Y" --auto-archive
```

## What It Does

The slash router is a thin adapter. It maps slash-style commands to:

- `status`
- `lint`
- `done`
- `archive`
- `next`

from the underlying `memory_maintain.py` CLI.

## Platform Mapping

If your host supports custom slash commands, map them to `tools/slash.py`.

Two starter files are included:

- `config/slash_commands.json`
- `config/slash_manifest.yaml`

These are generic reference formats, not guaranteed to match any one platform exactly.

## Recommendation

- Use the router as the stable command contract
- Adapt the manifest format per host platform if needed
- Keep the underlying memory file structure unchanged
- Prefer the `memory-*` prefix to avoid collisions with host-native slash commands
