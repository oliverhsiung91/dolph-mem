#!/usr/bin/env python3
"""PostToolUse hook: capture file modifications as structured observations.

Only captures when:
- An active session exists (memory/.active_session)
- Tool is Write, Edit, or MultiEdit (not Read/Bash)
- Minimum 5-second throttle between captures
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

# Resolve paths
_PLUGIN_ROOT = Path(__file__).resolve().parent.parent
_SKILL_ROOT = _PLUGIN_ROOT.parent
_SCRIPTS_DIR = _SKILL_ROOT / "scripts"

sys.path.insert(0, str(_SCRIPTS_DIR))

from memory_maintain import append_observation, _get_obs_store

CAPTURE_TOOLS = {"Write", "Edit", "MultiEdit"}
THROTTLE_SECONDS = 5


def main():
    # Read hook input
    try:
        input_data = json.load(sys.stdin)
    except Exception:
        input_data = {}

    # Always exit 0 — never block Claude
    output = {"continue": True, "suppressOutput": True}

    tool_name = input_data.get("tool_name", "")
    if tool_name not in CAPTURE_TOOLS:
        print(json.dumps(output))
        sys.exit(0)

    repo_root = Path(os.environ.get("PROJECT_MEMORY_ROOT", ".")).resolve()

    # Check active session
    active_path = repo_root / "memory" / ".active_session"
    if not active_path.exists():
        print(json.dumps(output))
        sys.exit(0)

    session_id = active_path.read_text().strip()
    if not session_id:
        print(json.dumps(output))
        sys.exit(0)

    # Throttle: check last capture time
    throttle_path = repo_root / "memory" / ".last_capture"
    now = time.time()
    if throttle_path.exists():
        try:
            last = float(throttle_path.read_text().strip())
            if now - last < THROTTLE_SECONDS:
                print(json.dumps(output))
                sys.exit(0)
        except (ValueError, OSError):
            pass

    # Extract file path
    tool_input = input_data.get("tool_input", {})
    file_path = tool_input.get("file_path", "")
    if not file_path:
        print(json.dumps(output))
        sys.exit(0)

    # Build title from operation
    op = tool_name.lower()
    basename = Path(file_path).name
    title = f"{op} {basename}"

    # Record observation
    try:
        append_observation(
            repo_root,
            obs_type="change",
            title=title,
            narrative="",
            files_modified=[file_path],
            session_id=session_id,
        )
    except Exception:
        pass  # Never fail Claude's workflow

    # Update throttle timestamp
    try:
        throttle_path.parent.mkdir(parents=True, exist_ok=True)
        throttle_path.write_text(str(now))
    except OSError:
        pass

    print(json.dumps(output))
    sys.exit(0)


if __name__ == "__main__":
    main()
