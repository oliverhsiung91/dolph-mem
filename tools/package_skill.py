#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Package project-memory-skill into a standalone directory.")
    parser.add_argument("--output", type=Path, required=True, help="Output directory")
    parser.add_argument("--force", action="store_true", help="Replace output if it exists")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    src = project_root()
    dst = args.output.resolve()
    if dst.exists():
        if not args.force:
            raise SystemExit(f"Output already exists: {dst}")
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    print(f"Packaged skill to {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
