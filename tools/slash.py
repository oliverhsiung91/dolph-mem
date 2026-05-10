#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.memory_maintain import main as memory_main


def extract_repo_root(argv: list[str]) -> tuple[str, list[str]]:
    repo_root = str(PROJECT_ROOT)
    cleaned: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token == "--repo-root":
            if index + 1 >= len(argv):
                raise SystemExit("--repo-root requires a value")
            repo_root = argv[index + 1]
            index += 2
            continue
        cleaned.append(token)
        index += 1
    return repo_root, cleaned


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Slash-style router for project memory skill.")
    parser.add_argument("slash_command", help="Slash command like /status, /done, /lint, /archive, /next")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="Arguments forwarded to the mapped command")
    return parser


def normalize_command(raw: str) -> str:
    command = raw.strip()
    if command.startswith("/"):
        command = command[1:]
    return command.replace("-", "_")


def route_command(command: str, forwarded: list[str], repo_root: str) -> list[str]:
    normalized = normalize_command(command)
    prefix = ["--repo-root", repo_root]
    mapping = {
        "status": "status",
        "memory_status": "status",
        "lint": "lint",
        "memory_lint": "lint",
        "done": "done",
        "memory_done": "done",
        "archive": "archive",
        "memory_archive": "archive",
        "next": "next",
        "memory_next": "next",
        "search": "search",
        "memory_search": "search",
    }
    if normalized not in mapping:
        raise SystemExit(f"Unsupported slash command: {command}")
    return prefix + [mapping[normalized]] + forwarded


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(argv or sys.argv[1:])
    repo_root, cleaned_argv = extract_repo_root(raw_argv)
    parser = build_parser()
    args = parser.parse_args(cleaned_argv)
    return memory_main(route_command(args.slash_command, args.args, repo_root))


if __name__ == "__main__":
    raise SystemExit(main())
