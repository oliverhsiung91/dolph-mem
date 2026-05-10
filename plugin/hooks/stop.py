#!/usr/bin/env python3
"""Stop hook: end the active session and clean up."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

from memory_maintain import end_session


def main():
    repo_root = Path(os.environ.get("PROJECT_MEMORY_ROOT", ".")).resolve()

    try:
        result = end_session(repo_root)
        # Log result to stderr for debugging
        import sys as _sys
        _sys.stderr.write(f"project-memory stop: {json.dumps(result)}\n")
    except Exception as e:
        import sys as _sys
        _sys.stderr.write(f"project-memory stop error: {e}\n")

    # Always exit 0
    print(json.dumps({}))
    sys.exit(0)


if __name__ == "__main__":
    main()
