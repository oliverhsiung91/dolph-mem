#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(src, dst)


def install_templates(target: Path, agent: str) -> None:
    root = project_root()
    templates = root / "templates"

    copy_file(templates / "TASKS.md", target / "TASKS.md")
    copy_file(templates / "PROGRESS.md", target / "PROGRESS.md")
    copy_file(templates / "memory" / "index.md", target / "memory" / "index.md")
    copy_file(templates / "memory" / "log.md", target / "memory" / "log.md")
    copy_file(
        templates / "memory" / "topics" / "topic_template.md",
        target / "memory" / "topics" / "topic_template.md",
    )
    copy_file(
        templates / "config" / "memory_config.json",
        target / "memory" / "config.json",
    )

    # Create sessions directory
    (target / "memory" / "sessions").mkdir(parents=True, exist_ok=True)

    if agent in {"codex", "both"}:
        copy_file(templates / "AGENTS.md", target / "AGENTS.md")
    if agent in {"claude", "both"}:
        copy_file(templates / "CLAUDE.md", target / "CLAUDE.md")


def install_scripts(target: Path) -> None:
    root = project_root()
    copy_file(root / "scripts" / "memory_maintain.py", target / "scripts" / "memory_maintain.py")
    copy_file(root / "tools" / "slash.py", target / "tools" / "slash.py")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Install project-memory-skill into a target repository.")
    parser.add_argument("--target", type=Path, required=True, help="Target repository path")
    parser.add_argument(
        "--agent",
        choices=["codex", "claude", "both"],
        default="both",
        help="Which agent instruction snippets to install",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    target = args.target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    install_templates(target, args.agent)
    install_scripts(target)
    copy_file(project_root() / "config" / "slash_commands.json", target / "config" / "slash_commands.json")
    copy_file(project_root() / "config" / "slash_manifest.yaml", target / "config" / "slash_manifest.yaml")
    print(f"Installed project-memory-skill into {target}")
    print(f"Agent mode: {args.agent}")

    # Check chromadb availability
    try:
        import chromadb  # noqa: F401
        print("ChromaDB detected. Enable semantic search with: export PROJECT_MEMORY_USE_CHROMADB=1")
    except ImportError:
        print("Tip: install chromadb (pip install chromadb) for semantic search, then set PROJECT_MEMORY_USE_CHROMADB=1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
