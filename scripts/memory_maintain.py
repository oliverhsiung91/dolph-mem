#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date
from datetime import datetime as dt_cls
from pathlib import Path
from typing import Iterable


def _obs_db_path(repo_root: Path) -> Path:
    """Path to ChromaDB observation storage."""
    return repo_root / "memory" / "observations"


def get_obs_store(repo_root: Path):
    """Get or create ObsStore instance. Returns None if chromadb is not enabled.

    ChromaDB is opt-in: set PROJECT_MEMORY_USE_CHROMADB=1 to enable semantic search.
    Without it, the system uses file-based storage (log.md) with keyword search.
    """
    if os.environ.get("PROJECT_MEMORY_USE_CHROMADB", "").strip() != "1":
        return None
    try:
        from obs_store import ObsStore
        return ObsStore(_obs_db_path(repo_root))
    except Exception as e:
        import sys as _sys
        _sys.stderr.write(f"project-memory: chromadb unavailable ({type(e).__name__}: {e}), using file fallback\n")
        return None


# Backward-compatible alias
_get_obs_store = get_obs_store


TOP_LEVEL_TASK_RE = re.compile(r"^- \[[ x~]\] ")
TOPIC_PATH_RE = re.compile(r"`?(memory/topics/[^`\s]+\.md)`?")
LOG_HEADING_RE = re.compile(r"^## \[(?P<date>[^\]]+)\] (?P<category>[^|]+)\| (?P<title>.+)$")

# ── Structured observation constants ────────────────────────────────────────
OBS_TYPES: dict[str, str] = {
    "feature":   "\U0001f7e3",
    "bugfix":    "\U0001f534",
    "discovery": "\U0001f535",
    "decision":  "\u2696\ufe0f",
    "change":    "\u2705",
    "refactor":  "\U0001f504",
}

_OBS_YAML_KV_RE = re.compile(r"^(\w+):\s*(.*)$")
_OBS_YAML_LIST_RE = re.compile(r'^\s+-\s+"?(.+?)"?\s*$')
_OBS_YAML_INLINE_LIST_RE = re.compile(r'^\[(.*)\]$')


@dataclass(frozen=True)
class Thresholds:
    in_progress_max: int = 5
    done_archive_threshold: int = 8
    log_max_lines: int = 200
    progress_max_lines: int = 120
    topic_max_lines: int = 250


@dataclass(frozen=True)
class StatusSnapshot:
    in_progress_count: int
    todo_count: int
    blocked_count: int
    done_count: int
    log_line_count: int
    progress_line_count: int
    topic_count: int
    overlong_topics: list[str]
    orphan_topics: list[str]
    topics_missing_next_steps: list[str]
    recent_log_titles: list[str]


# Import shared Observation from obs_store (single canonical definition)
try:
    from obs_store import Observation
except ImportError:
    @dataclass
    class Observation:
        id: int
        type: str
        title: str
        session_id: str
        timestamp: str
        narrative: str = ""
        facts: list[str] | None = None
        concepts: list[str] | None = None
        files_read: list[str] | None = None
        files_modified: list[str] | None = None


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _line_count(path: Path) -> int:
    return len(_read_text(path).splitlines())


def _split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        if line.startswith("## "):
            current = line[3:].strip()
            if current not in sections:
                sections[current] = []
            continue
        if current is not None:
            sections[current].append(line)
    return sections


def _task_blocks(section_lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in section_lines:
        if TOP_LEVEL_TASK_RE.match(line):
            if current:
                blocks.append(current)
            current = [line]
            continue
        if current:
            current.append(line)
    if current:
        blocks.append(current)
    return blocks


def _section_task_count(section_lines: list[str]) -> int:
    return sum(1 for line in section_lines if TOP_LEVEL_TASK_RE.match(line))


def _extract_topic_paths(text: str) -> set[str]:
    return {match.group(1) for match in TOPIC_PATH_RE.finditer(text)}


def _recent_log_titles(log_path: Path, limit: int = 3) -> list[str]:
    titles: list[str] = []
    for line in _read_text(log_path).splitlines():
        match = LOG_HEADING_RE.match(line.strip())
        if match:
            titles.append(match.group("title").strip())
    return titles[-limit:]


# ── Structured observation I/O ──────────────────────────────────────────────

def _parse_yaml_list(value: str) -> list[str]:
    """Parse a YAML inline list like [a, b] or detect multi-line list items."""
    inline = _OBS_YAML_INLINE_LIST_RE.match(value.strip())
    if inline:
        return [s.strip().strip('"').strip("'") for s in inline.group(1).split(",") if s.strip()]
    return []


def _parse_yaml_frontmatter(lines: list[str], start: int) -> tuple[dict[str, object], int]:
    """Parse YAML frontmatter starting at `start` (the opening --- line).
    Returns (metadata_dict, end_index) where end_index points to the line after closing ---.
    """
    meta: dict[str, object] = {}
    i = start + 1
    end = len(lines)
    while i < len(lines):
        if lines[i].strip() == "---":
            end = i + 1
            break
        kv_match = _OBS_YAML_KV_RE.match(lines[i])
        if kv_match:
            key, value = kv_match.group(1), kv_match.group(2).strip()
            # Try inline list [a, b]
            parsed = _parse_yaml_list(value)
            if parsed:
                meta[key] = parsed
            else:
                # Check for multi-line list on subsequent lines
                if value == "" or value == "[]" or value is None:
                    items: list[str] = []
                    j = i + 1
                    while j < len(lines) and _OBS_YAML_LIST_RE.match(lines[j]):
                        items.append(_OBS_YAML_LIST_RE.match(lines[j]).group(1))
                        j += 1
                    if items:
                        meta[key] = items
                        i = j
                        continue
                    meta[key] = [] if value in ("", "[]") else value
                else:
                    meta[key] = value.strip("\"'")
        i += 1
    return meta, end


# ── Observation parse cache ──────────────────────────────────────────────────
_obs_cache: dict[str, list[Observation]] = {}
_obs_cache_mtime: dict[str, float] = {}


def parse_observations(log_path: Path) -> list[Observation]:
    """Parse all observations from ChromaDB + legacy log.md.

    ChromaDB observations are primary. Legacy log.md entries are included
    for backward compatibility (id < 0). Results are cached by file mtime.
    """
    # Try ChromaDB first (no cache — ChromaDB manages its own)
    repo_root = log_path.parent.parent  # log_path = repo_root/memory/log.md
    store = _get_obs_store(repo_root)
    if store is not None:
        chroma_obs = store.get_all()
        # Also read legacy log.md entries
        legacy_obs = _parse_legacy_log(log_path)
        return chroma_obs + legacy_obs

    # Fallback: parse log.md directly
    return _parse_legacy_log(log_path)


def _parse_legacy_log(log_path: Path) -> list[Observation]:
    """Parse observations from legacy log.md format. Results cached by mtime."""
    key = str(log_path)
    try:
        current_mtime = log_path.stat().st_mtime if log_path.exists() else 0.0
    except OSError:
        current_mtime = 0.0
    if key in _obs_cache_mtime and _obs_cache_mtime.get(key) == current_mtime:
        return _obs_cache.get(key, [])
    text = _read_text(log_path)
    if not text.strip():
        return []
    lines = text.splitlines()
    observations: list[Observation] = []
    legacy_counter = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip() == "---":
            # Candidate for YAML frontmatter block
            meta, end = _parse_yaml_frontmatter(lines, i)
            if "id" in meta and "type" in meta and "title" in meta:
                # Collect narrative (everything between closing --- and next --- or EOF)
                narrative_lines: list[str] = []
                j = end
                while j < len(lines) and lines[j].strip() != "---":
                    narrative_lines.append(lines[j])
                    j += 1
                narrative = "\n".join(narrative_lines).strip()
                obs_id = int(meta["id"]) if isinstance(meta["id"], str) else meta["id"]
                observations.append(Observation(
                    id=obs_id,
                    type=str(meta.get("type", "change")),
                    title=str(meta.get("title", "")),
                    session_id=str(meta.get("session_id", "")),
                    timestamp=str(meta.get("timestamp", "")),
                    narrative=narrative,
                    facts=meta.get("facts") if isinstance(meta.get("facts"), list) else None,
                    concepts=meta.get("concepts") if isinstance(meta.get("concepts"), list) else None,
                    files_read=meta.get("files_read") if isinstance(meta.get("files_read"), list) else None,
                    files_modified=meta.get("files_modified") if isinstance(meta.get("files_modified"), list) else None,
                ))
                i = j
                continue
        elif LOG_HEADING_RE.match(line.strip()):
            # Legacy format: ## [date] category | title
            match = LOG_HEADING_RE.match(line.strip())
            if match:
                legacy_counter -= 1
                legacy_lines: list[str] = []
                j = i + 1
                while j < len(lines) and not lines[j].startswith("## ") and lines[j].strip() != "---":
                    legacy_lines.append(lines[j])
                    j += 1
                observations.append(Observation(
                    id=legacy_counter,
                    type="legacy",
                    title=match.group("title").strip(),
                    session_id="",
                    timestamp=match.group("date").strip(),
                    narrative="\n".join(legacy_lines).strip(),
                ))
                i = j
                continue
        i += 1
    # Update cache
    _obs_cache[key] = observations
    _obs_cache_mtime[key] = current_mtime
    return observations

def _next_observation_id(observations: list[Observation]) -> int:
    """Get the next observation ID from existing observations."""
    max_id = 0
    for obs in observations:
        if obs.id > max_id:
            max_id = obs.id
    return max_id + 1


def _format_yaml_list(items: list[str]) -> str:
    """Format a list as YAML multi-line items."""
    if not items:
        return "[]"
    return "\n".join(f'  - "{item}"' for item in items)


def append_observation(
    repo_root: Path,
    obs_type: str,
    title: str,
    narrative: str = "",
    facts: list[str] | None = None,
    concepts: list[str] | None = None,
    files_read: list[str] | None = None,
    files_modified: list[str] | None = None,
    session_id: str | None = None,
) -> int:
    """Append a structured observation. Writes to ChromaDB if available, else log.md."""
    store = _get_obs_store(repo_root)
    ts = dt_cls.now().strftime("%Y-%m-%dT%H:%M:%S")
    sid = session_id or ""

    if store is not None:
        obs_id = store.next_id()
        obs = Observation(
            id=obs_id, type=obs_type, title=title, session_id=sid,
            timestamp=ts, narrative=narrative,
            facts=facts or [], concepts=concepts or [],
            files_read=files_read or [], files_modified=files_modified or [],
        )
        store.add(obs)
        return obs_id

    # Fallback: write to log.md (no chromadb available)
    log_path = repo_root / "memory" / "log.md"
    _ensure_memory_log(log_path)
    existing = parse_observations(log_path)
    obs_id = _next_observation_id(existing)

    lines = [
        "---", f"id: {obs_id}", f"type: {obs_type}", f'title: "{title}"',
        f'session_id: "{sid}"', f'timestamp: "{ts}"', "facts:",
    ]
    lines.extend(f'  - "{f}"' for f in (facts or []))
    if not facts:
        lines.append("  []")
    lines.append("concepts:")
    lines.extend(f'  - "{c}"' for c in (concepts or []))
    if not concepts:
        lines.append("  []")
    lines.append("files_read:")
    lines.extend(f'  - "{f}"' for f in (files_read or []))
    if not files_read:
        lines.append("  []")
    lines.append("files_modified:")
    lines.extend(f'  - "{f}"' for f in (files_modified or []))
    if not files_modified:
        lines.append("  []")
    lines.append("---")
    if narrative:
        lines.append("")
        lines.extend(narrative.splitlines())
    lines.append("")
    entry = "\n".join(lines)
    existing_text = _read_text(log_path).rstrip()
    _write_text(log_path, existing_text + "\n\n" + entry + "\n")
    # Invalidate cache for this log file
    _obs_cache.pop(str(log_path), None)
    _obs_cache_mtime.pop(str(log_path), None)
    return obs_id


# ── Session management ──────────────────────────────────────────────────────

def generate_session_id() -> str:
    """Generate a timestamp-based session ID: YYYY-MM-DD_HHMMSS."""
    return dt_cls.now().strftime("%Y-%m-%d_%H%M%S")


def _active_session_path(repo_root: Path) -> Path:
    return repo_root / "memory" / ".active_session"


def _session_dir(repo_root: Path) -> Path:
    return repo_root / "memory" / "sessions"


def start_session(repo_root: Path, project: str = "") -> str:
    """Create a new session, write session metadata, and mark it as active.
    Returns session_id."""
    session_id = generate_session_id()
    sessions_dir = _session_dir(repo_root)
    sessions_dir.mkdir(parents=True, exist_ok=True)

    session_path = sessions_dir / f"{session_id}.md"
    ts = dt_cls.now().isoformat()
    content = (
        f"---\n"
        f"session_id: \"{session_id}\"\n"
        f"started_at: \"{ts}\"\n"
        f"project: \"{project}\"\n"
        f"observation_count: 0\n"
        f"status: active\n"
        f"---\n\n"
        f"# Session {session_id}\n\n"
        f"Started at {ts}.\n"
    )
    _write_text(session_path, content)

    # Mark as active
    _write_text(_active_session_path(repo_root), session_id)
    return session_id


def get_active_session(repo_root: Path) -> str | None:
    """Get the currently active session ID, or None."""
    path = _active_session_path(repo_root)
    if path.exists():
        sid = _read_text(path).strip()
        return sid if sid else None
    return None


def end_session(repo_root: Path, session_id: str | None = None, summary: str = "") -> dict[str, str]:
    """End the active session (or specified session). Marks it as completed."""
    sid = session_id or get_active_session(repo_root)
    if not sid:
        return {"error": "No active session"}

    session_path = _session_dir(repo_root) / f"{sid}.md"
    if not session_path.exists():
        return {"error": f"Session {sid} not found"}

    # Count observations for this session
    log_path = repo_root / "memory" / "log.md"
    observations = parse_observations(log_path)
    session_obs = [o for o in observations if o.session_id == sid]
    obs_count = len(session_obs)

    # Preserve original project from session file
    existing_text = _read_text(session_path)
    project = ""
    for line in existing_text.splitlines():
        if line.startswith("project:"):
            project = line.split(":", 1)[1].strip().strip('"')
            break

    # Update session file
    ts = dt_cls.now().isoformat()
    content = (
        f"---\n"
        f"session_id: \"{sid}\"\n"
        f"ended_at: \"{ts}\"\n"
        f"project: \"{project}\"\n"
        f"observation_count: {obs_count}\n"
        f"status: completed\n"
        f"---\n\n"
        f"# Session {sid}\n\n"
        f"Completed at {ts}. {obs_count} observations recorded.\n"
    )
    if summary:
        content += f"\n## Summary\n\n{summary}\n"
    _write_text(session_path, content)

    # Clear active session
    active_path = _active_session_path(repo_root)
    if active_path.exists():
        sid_check = _read_text(active_path).strip()
        if sid_check == sid:
            active_path.unlink()

    return {"session_id": sid, "observation_count": obs_count, "status": "completed"}


def _topic_files(repo_root: Path) -> list[Path]:
    topics_dir = repo_root / "memory" / "topics"
    if not topics_dir.exists():
        return []
    return sorted(
        path for path in topics_dir.glob("*.md") if not path.name.endswith("template.md")
    )


def _quarter_stamp(today: date) -> str:
    quarter = (today.month - 1) // 3 + 1
    return f"{today.year}_Q{quarter}"


def _month_stamp(today: date) -> str:
    return f"{today.year}_{today.month:02d}"


def collect_status(repo_root: Path, thresholds: Thresholds) -> StatusSnapshot:
    tasks_path = repo_root / "TASKS.md"
    progress_path = repo_root / "PROGRESS.md"
    log_path = repo_root / "memory" / "log.md"
    index_path = repo_root / "memory" / "index.md"

    task_sections = _split_sections(_read_text(tasks_path).splitlines())
    in_progress_lines = task_sections.get("In Progress", [])
    todo_lines = task_sections.get("Todo", [])
    blocked_lines = task_sections.get("Blocked", [])
    done_lines = task_sections.get("Done", [])

    task_refs = _extract_topic_paths(_read_text(tasks_path))
    index_refs = _extract_topic_paths(_read_text(index_path))

    overlong_topics: list[str] = []
    orphan_topics: list[str] = []
    topics_missing_next_steps: list[str] = []
    for topic_path in _topic_files(repo_root):
        relative = topic_path.relative_to(repo_root).as_posix()
        line_count = _line_count(topic_path)
        if line_count > thresholds.topic_max_lines:
            overlong_topics.append(relative)
        text = _read_text(topic_path)
        if not re.search(r"^##+ Next Steps\b", text, flags=re.MULTILINE):
            topics_missing_next_steps.append(relative)
        if relative not in task_refs and relative not in index_refs:
            orphan_topics.append(relative)

    return StatusSnapshot(
        in_progress_count=_section_task_count(in_progress_lines),
        todo_count=_section_task_count(todo_lines),
        blocked_count=_section_task_count(blocked_lines),
        done_count=_section_task_count(done_lines),
        log_line_count=_line_count(log_path),
        progress_line_count=_line_count(progress_path),
        topic_count=len(_topic_files(repo_root)),
        overlong_topics=overlong_topics,
        orphan_topics=orphan_topics,
        topics_missing_next_steps=topics_missing_next_steps,
        recent_log_titles=_recent_log_titles(log_path),
    )


def collect_lint_warnings(status: StatusSnapshot, thresholds: Thresholds) -> list[str]:
    warnings: list[str] = []
    if status.in_progress_count > thresholds.in_progress_max:
        warnings.append(
            f"In Progress task count {status.in_progress_count} exceeds recommended limit {thresholds.in_progress_max}."
        )
    if status.progress_line_count > thresholds.progress_max_lines:
        warnings.append(
            f"PROGRESS.md line count {status.progress_line_count} exceeds threshold {thresholds.progress_max_lines}."
        )
    if status.overlong_topics:
        warnings.append(f"Overlong topic pages: {', '.join(status.overlong_topics)}")
    if status.orphan_topics:
        warnings.append(f"Orphan topic pages: {', '.join(status.orphan_topics)}")
    if status.topics_missing_next_steps:
        warnings.append(f"Topic pages missing Next Steps: {', '.join(status.topics_missing_next_steps)}")
    return warnings


def _render_status(status: StatusSnapshot, warnings: list[str]) -> dict[str, object]:
    payload = asdict(status)
    payload["warnings"] = warnings
    return payload


def _print_payload(payload: dict[str, object], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    for key, value in payload.items():
        if isinstance(value, list):
            print(f"{key}: {len(value)}")
            for item in value:
                print(f"  - {item}")
        else:
            print(f"{key}: {value}")


def _ensure_memory_log(log_path: Path) -> None:
    if not log_path.exists():
        _write_text(log_path, "# Memory Log\n")


def append_memory_log(repo_root: Path, title: str, items: Iterable[str], category: str = "memory") -> None:
    log_path = repo_root / "memory" / "log.md"
    _ensure_memory_log(log_path)
    existing = _read_text(log_path).rstrip()
    today = date.today().isoformat()
    bullet_lines = list(items) or ["Session completed"]
    entry_lines = [f"## [{today}] {category} | {title}", ""]
    entry_lines.extend(f"- {item}" for item in bullet_lines)
    content = existing + "\n\n" + "\n".join(entry_lines) + "\n"
    _write_text(log_path, content)


def _archive_log_if_needed(repo_root: Path, thresholds: Thresholds, force: bool) -> Path | None:
    log_path = repo_root / "memory" / "log.md"
    line_count = _line_count(log_path)
    if not force and line_count <= thresholds.log_max_lines:
        return None

    today = date.today()
    archive_path = repo_root / "memory" / "archive" / f"memory_log_{_month_stamp(today)}.md"
    log_text = _read_text(log_path).strip()
    if not log_text:
        return None

    if archive_path.exists():
        archive_text = _read_text(archive_path).rstrip() + "\n\n" + log_text + "\n"
    else:
        archive_text = f"# Memory Log Archive — {_month_stamp(today)}\n\n{log_text}\n"
    _write_text(archive_path, archive_text)

    reset_text = (
        "# Memory Log\n\n"
        f"Archived previous entries to `memory/archive/{archive_path.name}` on {today.isoformat()}.\n"
    )
    _write_text(log_path, reset_text)
    return archive_path


def _find_section_bounds(lines: list[str], heading: str) -> tuple[int, int, int] | None:
    header = f"## {heading}"
    for index, line in enumerate(lines):
        if line == header:
            end = len(lines)
            for candidate in range(index + 1, len(lines)):
                if lines[candidate].startswith("## "):
                    end = candidate
                    break
            return index, index + 1, end
    return None


def _render_task_blocks(blocks: list[list[str]]) -> list[str]:
    rendered = [""]
    for index, block in enumerate(blocks):
        rendered.extend(block)
        if index != len(blocks) - 1:
            rendered.append("")
    if not blocks:
        rendered.append("")
    return rendered


def _archive_done_tasks_if_needed(repo_root: Path, thresholds: Thresholds, force: bool) -> Path | None:
    tasks_path = repo_root / "TASKS.md"
    lines = _read_text(tasks_path).splitlines()
    bounds = _find_section_bounds(lines, "Done")
    if bounds is None:
        return None
    _, content_start, section_end = bounds
    section_lines = lines[content_start:section_end]
    blocks = _task_blocks(section_lines)
    completed_blocks = [block for block in blocks if block and block[0].startswith("- [x]")]
    remaining_blocks = [block for block in blocks if block and not block[0].startswith("- [x]")]

    if not completed_blocks:
        return None
    if not force and len(completed_blocks) <= thresholds.done_archive_threshold:
        return None

    today = date.today()
    archive_path = repo_root / "memory" / "archive" / f"tasks_done_{_quarter_stamp(today)}.md"
    archived_blocks = "\n\n".join("\n".join(block).rstrip() for block in completed_blocks)
    if archive_path.exists():
        archive_text = _read_text(archive_path).rstrip() + "\n\n"
    else:
        archive_text = f"# Tasks Done Archive — {_quarter_stamp(today)}\n"
    archive_text += f"## Archived from TASKS.md on {today.isoformat()}\n\n{archived_blocks}\n"
    _write_text(archive_path, archive_text)

    new_lines = lines[:content_start] + _render_task_blocks(remaining_blocks) + lines[section_end:]
    _write_text(tasks_path, "\n".join(new_lines) + "\n")
    return archive_path


def archive_memory(repo_root: Path, thresholds: Thresholds, force: bool) -> dict[str, str]:
    archived: dict[str, str] = {}
    log_archive = _archive_log_if_needed(repo_root, thresholds, force)
    if log_archive is not None:
        archived["log_archive"] = log_archive.relative_to(repo_root).as_posix()
    tasks_archive = _archive_done_tasks_if_needed(repo_root, thresholds, force)
    if tasks_archive is not None:
        archived["tasks_archive"] = tasks_archive.relative_to(repo_root).as_posix()
    return archived


def suggest_next_task(repo_root: Path) -> dict[str, str]:
    tasks_path = repo_root / "TASKS.md"
    sections = _split_sections(_read_text(tasks_path).splitlines())
    for section_name in ("In Progress", "Todo"):
        section_lines = sections.get(section_name, [])
        blocks = _task_blocks(section_lines)
        for block in blocks:
            if not block:
                continue
            title_line = block[0]
            # Skip completed [x] and cancelled [~] tasks
            if title_line.startswith("- [x]") or title_line.startswith("- [~]"):
                continue
            match = TOP_LEVEL_TASK_RE.match(title_line)
            if match:
                # Extract title after checkbox: "- [ ] title" -> "title"
                title = re.sub(r"^- \[.\]\s*", "", title_line).strip()
                description = ""
                for line in block[1:]:
                    stripped = line.strip()
                    if stripped and not stripped.startswith("- "):
                        description = stripped
                        break
                return {
                    "recommended_task": title,
                    "section": section_name,
                    "reason": "first available in section",
                    "description": description,
                }
    return {"recommended_task": None, "section": None, "reason": "no tasks found", "description": ""}


def search_memory(repo_root: Path, query: str, limit: int = 20) -> dict[str, object]:
    targets: list[Path] = []
    for name in ("TASKS.md", "PROGRESS.md", "DECISIONS.md", "ERROR_LOG.md"):
        p = repo_root / name
        if p.exists():
            targets.append(p)
    log_path = repo_root / "memory" / "log.md"
    if log_path.exists():
        targets.append(log_path)
    for pattern_dir in (
        repo_root / "memory" / "daily",
        repo_root / "memory" / "topics",
    ):
        if pattern_dir.exists():
            targets.extend(sorted(pattern_dir.glob("*.md")))
    query_lower = query.lower()
    results: list[dict[str, object]] = []
    total_matches = 0
    limit_reached = False
    for target in targets:
        try:
            lines = _read_text(target).splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        relative = target.relative_to(repo_root).as_posix()
        for line_num, line in enumerate(lines, 1):
            if query_lower in line.lower():
                total_matches += 1
                if not limit_reached:
                    results.append({
                        "file": relative,
                        "line": line_num,
                        "text": line.strip()[:200],
                    })
                    if len(results) >= limit:
                        limit_reached = True
        if limit_reached:
            break
    return {"query": query, "total_matches": total_matches, "returned": len(results), "results": results}


# ── 3-Layer structured observation search ───────────────────────────────────

def _estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token."""
    return max(1, len(text) // 4)


def _format_timestamp(ts: str) -> str:
    """Format ISO timestamp to short display: '2:30 PM'."""
    try:
        dt = dt_cls.fromisoformat(ts)
        hour = dt.hour % 12 or 12
        minute = dt.minute
        ampm = "AM" if dt.hour < 12 else "PM"
        return f"{hour}:{minute:02d} {ampm}"
    except (ValueError, TypeError):
        return ts


def search_observations(
    repo_root: Path,
    query: str,
    limit: int = 20,
    obs_type: str | None = None,
    date_start: str | None = None,
    date_end: str | None = None,
    order_by: str = "date_desc",
) -> dict[str, object]:
    """Layer 1: Return observation index matching query (~50 tokens each).
    Uses ChromaDB semantic search if available, falls back to keyword search."""
    store = _get_obs_store(repo_root)
    if store is not None and query:
        # ChromaDB semantic search
        results = store.search(query, limit=limit, obs_type=obs_type,
                               date_start=date_start, date_end=date_end)
        return {
            "query": query, "mode": "semantic",
            "total_matches": len(results), "returned": len(results),
            "results": results,
        }

    # Fallback: keyword search on log.md
    log_path = repo_root / "memory" / "log.md"
    observations = parse_observations(log_path)

    if obs_type:
        observations = [o for o in observations if o.type == obs_type]
    if date_start:
        observations = [o for o in observations if o.timestamp >= date_start]
    if date_end:
        observations = [o for o in observations if o.timestamp <= date_end]
    if query:
        query_lower = query.lower()
        matched: list[Observation] = []
        for o in observations:
            searchable = f"{o.title} {o.narrative} {' '.join(o.facts or [])} {' '.join(o.concepts or [])}"
            if query_lower in searchable.lower():
                matched.append(o)
        observations = matched

    if order_by == "date_asc":
        observations.sort(key=lambda o: (o.timestamp, o.id))
    else:
        observations.sort(key=lambda o: (o.timestamp, o.id), reverse=True)

    # Build index
    total = len(observations)
    results = observations[:limit]
    index = []
    for o in results:
        emoji = OBS_TYPES.get(o.type, "?")
        all_text = f"{o.title} {o.narrative}"
        index.append({
            "id": o.id,
            "type": emoji,
            "type_name": o.type,
            "title": o.title,
            "time": _format_timestamp(o.timestamp),
            "tokens": _estimate_tokens(all_text),
        })
    return {
        "query": query,
        "total_matches": total,
        "returned": len(index),
        "results": index,
    }


def timeline_observations(
    repo_root: Path,
    anchor_id: int,
    depth_before: int = 3,
    depth_after: int = 3,
) -> dict[str, object]:
    """Layer 2: Return observations surrounding an anchor ID for context."""
    store = _get_obs_store(repo_root)
    if store is not None:
        return store.timeline(anchor_id, depth_before=depth_before, depth_after=depth_after)

    # Fallback: parse log.md
    log_path = repo_root / "memory" / "log.md"
    observations = parse_observations(log_path)
    observations.sort(key=lambda o: (o.timestamp, o.id))

    anchor_idx = None
    for i, o in enumerate(observations):
        if o.id == anchor_id:
            anchor_idx = i
            break

    if anchor_idx is None:
        return {"anchor_id": anchor_id, "error": "Observation not found", "results": []}

    start = max(0, anchor_idx - depth_before)
    end = min(len(observations), anchor_idx + depth_after + 1)
    window = observations[start:end]

    results = []
    for o in window:
        emoji = OBS_TYPES.get(o.type, "?")
        summary = o.narrative[:200] + ("..." if len(o.narrative) > 200 else "") if o.narrative else ""
        results.append({
            "id": o.id,
            "type": emoji,
            "type_name": o.type,
            "title": o.title,
            "time": _format_timestamp(o.timestamp),
            "summary": summary,
            "facts_count": len(o.facts or []),
            "files_count": len((o.files_read or []) + (o.files_modified or [])),
        })
    return {
        "anchor_id": anchor_id,
        "anchor_title": observations[anchor_idx].title,
        "window_size": len(window),
        "results": results,
    }


def get_observations(
    repo_root: Path,
    ids: list[int],
) -> dict[str, object]:
    """Layer 3: Return full observation details for specified IDs."""
    store = _get_obs_store(repo_root)
    if store is not None:
        chroma_obs = store.get(ids)
        results = []
        for o in chroma_obs:
            results.append({
                "id": o.id,
                "type": o.type,
                "type_emoji": OBS_TYPES.get(o.type, "?"),
                "title": o.title,
                "session_id": o.session_id,
                "timestamp": o.timestamp,
                "narrative": o.narrative,
                "facts": o.facts or [],
                "concepts": o.concepts or [],
                "files_read": o.files_read or [],
                "files_modified": o.files_modified or [],
                "tokens": max(1, len(f"{o.title} {o.narrative}") // 4),
            })
        not_found = [i for i in ids if i not in {o.id for o in chroma_obs}]
        return {"found": len(results), "not_found": not_found, "results": results}

    # Fallback: parse log.md
    log_path = repo_root / "memory" / "log.md"
    observations = parse_observations(log_path)
    id_map = {o.id: o for o in observations if o.id >= 0}

    results = []
    not_found = []
    for oid in ids:
        o = id_map.get(oid)
        if o is None:
            not_found.append(oid)
            continue
        results.append({
            "id": o.id,
            "type": o.type,
            "type_emoji": OBS_TYPES.get(o.type, "?"),
            "title": o.title,
            "session_id": o.session_id,
            "timestamp": o.timestamp,
            "narrative": o.narrative,
            "facts": o.facts or [],
            "concepts": o.concepts or [],
            "files_read": o.files_read or [],
            "files_modified": o.files_modified or [],
            "tokens": _estimate_tokens(f"{o.title} {o.narrative}"),
        })
    return {
        "found": len(results),
        "not_found": not_found,
        "results": results,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Maintain repository memory files.")
    parser.add_argument("--repo-root", type=Path, default=_default_repo_root(), help="Repository root path")
    parser.add_argument("--in-progress-max", type=int, default=5)
    parser.add_argument("--done-archive-threshold", type=int, default=8)
    parser.add_argument("--log-max-lines", type=int, default=200)
    parser.add_argument("--progress-max-lines", type=int, default=120)
    parser.add_argument("--topic-max-lines", type=int, default=250)

    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="Print memory status summary")
    status_parser.add_argument("--json", action="store_true", help="Emit JSON output")

    lint_parser = subparsers.add_parser("lint", help="Check memory hygiene warnings")
    lint_parser.add_argument("--json", action="store_true", help="Emit JSON output")

    done_parser = subparsers.add_parser("done", help="Append a session log entry and optionally archive")
    done_parser.add_argument("--title", required=True, help="Log entry title")
    done_parser.add_argument("--category", default="memory", help="Log entry category")
    done_parser.add_argument("--item", action="append", default=[], help="Log bullet item")
    done_parser.add_argument("--auto-archive", action="store_true", help="Archive if thresholds are exceeded")
    done_parser.add_argument("--json", action="store_true", help="Emit JSON output")

    archive_parser = subparsers.add_parser("archive", help="Archive log or done tasks when thresholds are exceeded")
    archive_parser.add_argument("--force", action="store_true", help="Archive even if thresholds are not exceeded")
    archive_parser.add_argument("--json", action="store_true", help="Emit JSON output")

    next_parser = subparsers.add_parser("next", help="Suggest the next task to focus on")
    next_parser.add_argument("--json", action="store_true", help="Emit JSON output")

    search_parser = subparsers.add_parser("search", help="Search memory files for keywords")
    search_parser.add_argument("query", help="Search query string")
    search_parser.add_argument("--limit", type=int, default=20, help="Max results")
    search_parser.add_argument("--json", action="store_true", help="Emit JSON output")

    observe_parser = subparsers.add_parser("observe", help="Record a structured observation")
    observe_parser.add_argument("--type", required=True, choices=list(OBS_TYPES.keys()), dest="obs_type")
    observe_parser.add_argument("--title", required=True)
    observe_parser.add_argument("--narrative", default="")
    observe_parser.add_argument("--fact", action="append", default=[], help="Fact bullet")
    observe_parser.add_argument("--concept", action="append", default=[], help="Concept tag")
    observe_parser.add_argument("--file-read", action="append", default=[], help="File read")
    observe_parser.add_argument("--file-modified", action="append", default=[], help="File modified")
    observe_parser.add_argument("--session-id", default=None)
    observe_parser.add_argument("--json", action="store_true", help="Emit JSON output")

    search_obs_parser = subparsers.add_parser("search-obs", help="Layer 1: Search observation index")
    search_obs_parser.add_argument("query", help="Search query")
    search_obs_parser.add_argument("--limit", type=int, default=20)
    search_obs_parser.add_argument("--type", dest="obs_type", default=None, choices=list(OBS_TYPES.keys()))
    search_obs_parser.add_argument("--date-start", default=None)
    search_obs_parser.add_argument("--date-end", default=None)
    search_obs_parser.add_argument("--json", action="store_true")

    timeline_parser = subparsers.add_parser("timeline", help="Layer 2: Get context around an observation")
    timeline_parser.add_argument("anchor_id", type=int, help="Anchor observation ID")
    timeline_parser.add_argument("--before", type=int, default=3)
    timeline_parser.add_argument("--after", type=int, default=3)
    timeline_parser.add_argument("--json", action="store_true")

    get_obs_parser = subparsers.add_parser("get-obs", help="Layer 3: Get full observation details")
    get_obs_parser.add_argument("ids", type=int, nargs="+", help="Observation IDs")
    get_obs_parser.add_argument("--json", action="store_true")

    session_parser = subparsers.add_parser("session", help="Session management")
    session_sub = session_parser.add_subparsers(dest="session_cmd", required=True)
    session_start = session_sub.add_parser("start", help="Start a new session")
    session_start.add_argument("--project", default="")
    session_start.add_argument("--json", action="store_true")
    session_end = session_sub.add_parser("end", help="End the active session")
    session_end.add_argument("--summary", default="")
    session_end.add_argument("--json", action="store_true")
    session_status = session_sub.add_parser("status", help="Show active session")
    session_status.add_argument("--json", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    thresholds = Thresholds(
        in_progress_max=args.in_progress_max,
        done_archive_threshold=args.done_archive_threshold,
        log_max_lines=args.log_max_lines,
        progress_max_lines=args.progress_max_lines,
        topic_max_lines=args.topic_max_lines,
    )
    repo_root = args.repo_root.resolve()

    if args.command == "status":
        status = collect_status(repo_root, thresholds)
        warnings = collect_lint_warnings(status, thresholds)
        _print_payload(_render_status(status, warnings), args.json)
        return 0

    if args.command == "lint":
        status = collect_status(repo_root, thresholds)
        warnings = collect_lint_warnings(status, thresholds)
        payload = _render_status(status, warnings)
        _print_payload(payload, args.json)
        return 1 if warnings else 0

    if args.command == "done":
        append_memory_log(repo_root, args.title, args.item, category=args.category)
        archived: dict[str, str] = {}
        if args.auto_archive:
            archived = archive_memory(repo_root, thresholds, force=False)
        payload = {
            "logged": True,
            "title": args.title,
            "category": args.category,
            "items": args.item,
            "archived": archived,
        }
        _print_payload(payload, args.json)
        return 0

    if args.command == "archive":
        archived = archive_memory(repo_root, thresholds, force=args.force)
        payload = {
            "archived": archived,
            "did_archive": bool(archived),
        }
        _print_payload(payload, args.json)
        return 0

    if args.command == "next":
        payload = suggest_next_task(repo_root)
        _print_payload(payload, args.json)
        return 0

    if args.command == "search":
        payload = search_memory(repo_root, args.query, limit=args.limit)
        _print_payload(payload, args.json)
        return 0

    if args.command == "observe":
        obs_id = append_observation(
            repo_root, args.obs_type, args.title, args.narrative,
            facts=args.fact, concepts=args.concept,
            files_read=args.file_read, files_modified=args.file_modified,
            session_id=args.session_id,
        )
        payload = {"observation_id": obs_id, "type": args.obs_type, "title": args.title}
        _print_payload(payload, args.json)
        return 0

    if args.command == "search-obs":
        payload = search_observations(
            repo_root, args.query, limit=args.limit,
            obs_type=args.obs_type, date_start=args.date_start, date_end=args.date_end,
        )
        _print_payload(payload, args.json)
        return 0

    if args.command == "timeline":
        payload = timeline_observations(
            repo_root, args.anchor_id, depth_before=args.before, depth_after=args.after,
        )
        _print_payload(payload, args.json)
        return 0

    if args.command == "get-obs":
        payload = get_observations(repo_root, args.ids)
        _print_payload(payload, args.json)
        return 0

    if args.command == "session":
        if args.session_cmd == "start":
            sid = start_session(repo_root, project=args.project)
            payload = {"session_id": sid, "status": "active"}
            _print_payload(payload, args.json)
            return 0
        if args.session_cmd == "end":
            payload = end_session(repo_root, summary=args.summary)
            _print_payload(payload, args.json)
            return 0
        if args.session_cmd == "status":
            sid = get_active_session(repo_root)
            payload = {"active_session": sid}
            _print_payload(payload, args.json)
            return 0

    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
