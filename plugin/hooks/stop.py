#!/usr/bin/env python3
"""Stop hook: end session + dump stdin for diagnostic."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

DEBUG_FILE = "/tmp/dolph_mem_stop_debug.json"


def main():
    # 1. Dump stdin to debug file
    stdin_data = {}
    try:
        raw = sys.stdin.read()
        if raw.strip():
            stdin_data = json.loads(raw)
    except Exception as e:
        stdin_data = {"error": str(e), "raw": raw[:500] if raw else ""}

    with open(DEBUG_FILE, "w") as f:
        json.dump(stdin_data, f, indent=2, ensure_ascii=False)

    # 2. Also dump environment variables
    env_data = {k: v for k, v in os.environ.items() if "CLAUDE" in k or "CODEX" in k or "PROJECT" in k}
    with open("/tmp/dolph_mem_stop_env.json", "w") as f:
        json.dump(env_data, f, indent=2)

    # 3. End session as usual
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))
    from memory_maintain import end_session

    repo_root = Path(os.environ.get("PROJECT_MEMORY_ROOT", ".")).resolve()
    try:
        result = end_session(repo_root)
        sys.stderr.write(f"dolph-mem stop: {json.dumps(result)}\n")
    except Exception as e:
        sys.stderr.write(f"dolph-mem stop error: {e}\n")

    print(json.dumps({}))
    sys.exit(0)


if __name__ == "__main__":
    main()
