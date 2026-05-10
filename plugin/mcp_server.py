#!/usr/bin/env python3
"""MCP server for project-memory-skill.

Exposes memory management tools via the Model Context Protocol.
Uses stdio transport for Claude Code integration.

Dependencies: mcp>=1.0.0
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Resolve paths: plugin lives at plugin/, scripts at ../scripts/
_PLUGIN_ROOT = Path(__file__).resolve().parent
_SKILL_ROOT = _PLUGIN_ROOT.parent
_SCRIPTS_DIR = _SKILL_ROOT / "scripts"

# Make scripts importable
if str(_SCRIPTS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR.parent))

from scripts.memory_maintain import (
    Thresholds,
    archive_memory,
    append_memory_log,
    append_observation,
    collect_lint_warnings,
    collect_status,
    end_session,
    get_active_session,
    get_observations,
    search_memory,
    search_observations,
    start_session,
    suggest_next_task,
    timeline_observations,
    _render_status,
)

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("project-memory")

# Resolve repo root: env var override, or fall back to CWD
_REPO_ROOT = Path(os.environ.get("PROJECT_MEMORY_ROOT", ".")).resolve()

# Startup diagnostic: warn if repo root has no TASKS.md
if not (_REPO_ROOT / "TASKS.md").exists():
    import warnings
    warnings.warn(
        f"project-memory: TASKS.md not found at {_REPO_ROOT}. "
        f"Set PROJECT_MEMORY_ROOT to your project root.",
        stacklevel=2,
    )


def _thresholds() -> Thresholds:
    return Thresholds()


# ── Tools ──────────────────────────────────────────────────────────────

@mcp.tool()
def memory_status() -> dict:
    """Show current project memory status: task counts, log sizes, topic health, and warnings.

    Use at session start to orient yourself, or when the user asks about memory state.
    """
    thresholds = _thresholds()
    status = collect_status(_REPO_ROOT, thresholds)
    warnings = collect_lint_warnings(status, thresholds)
    return _render_status(status, warnings)


@mcp.tool()
def memory_lint() -> dict:
    """Run memory hygiene checks: oversized files, orphan topics, missing next steps, task bloat.

    Returns the same structure as memory_status plus specific warnings.
    Exit code 1 if any warnings are found.
    """
    thresholds = _thresholds()
    status = collect_status(_REPO_ROOT, thresholds)
    warnings = collect_lint_warnings(status, thresholds)
    payload = _render_status(status, warnings)
    payload["has_warnings"] = bool(warnings)
    return payload


@mcp.tool()
def memory_done(title: str, items: list[str] | None = None, category: str = "memory", auto_archive: bool = True) -> dict:
    """Append a session summary to the memory log and optionally archive old entries.

    Use at session end to record accomplishments and next steps.
    """
    append_memory_log(_REPO_ROOT, title, items or [], category=category)
    archived: dict[str, str] = {}
    if auto_archive:
        archived = archive_memory(_REPO_ROOT, _thresholds(), force=False)
    return {
        "logged": True,
        "title": title,
        "category": category,
        "items": items or [],
        "archived": archived,
    }


@mcp.tool()
def memory_archive(force: bool = False) -> dict:
    """Archive old log entries and completed tasks when thresholds are exceeded.

    Use when memory files feel bloated or before starting a new phase.
    """
    archived = archive_memory(_REPO_ROOT, _thresholds(), force=force)
    return {
        "archived": archived,
        "did_archive": bool(archived),
    }


@mcp.tool()
def memory_next() -> dict:
    """Suggest the next task to focus on based on current TASKS.md state.

    Analyzes In Progress and Todo sections to recommend the most actionable task.
    """
    return suggest_next_task(_REPO_ROOT)


@mcp.tool()
def memory_search(query: str, limit: int = 20) -> dict:
    """Search across all memory files for keywords (case-insensitive).

    Scans TASKS.md, PROGRESS.md, DECISIONS.md, memory/log.md, memory/daily/*, memory/topics/*.
    Returns matching lines with file path and line number.
    """
    return search_memory(_REPO_ROOT, query, limit=limit)


# ── Structured observation tools ────────────────────────────────────────────

@mcp.tool()
def memory_observe(
    obs_type: str,
    title: str,
    narrative: str = "",
    facts: list[str] | None = None,
    concepts: list[str] | None = None,
    files_read: list[str] | None = None,
    files_modified: list[str] | None = None,
    session_id: str | None = None,
) -> dict:
    """Record a structured observation to the memory log.

    Observation types: feature, bugfix, discovery, decision, change, refactor.
    Each observation gets an auto-incremented ID, timestamp, and optional session tracking.
    """
    obs_id = append_observation(
        _REPO_ROOT, obs_type, title, narrative,
        facts=facts, concepts=concepts,
        files_read=files_read, files_modified=files_modified,
        session_id=session_id,
    )
    return {"observation_id": obs_id, "type": obs_type, "title": title}


@mcp.tool()
def memory_search_observations(
    query: str,
    limit: int = 20,
    obs_type: str | None = None,
    date_start: str | None = None,
    date_end: str | None = None,
) -> dict:
    """Layer 1 search: return structured observation index matching query (~50 tokens each).

    Returns ID, type emoji, title, time, and token estimate.
    Use memory_timeline to get context around specific results, then memory_get_observations for full details.
    """
    return search_observations(
        _REPO_ROOT, query, limit=limit,
        obs_type=obs_type, date_start=date_start, date_end=date_end,
    )


@mcp.tool()
def memory_timeline(
    anchor_id: int,
    depth_before: int = 3,
    depth_after: int = 3,
) -> dict:
    """Layer 2 search: return observations surrounding an anchor for context.

    Shows a window of observations around the specified anchor ID with summaries.
    Useful for understanding what happened before and after a specific event.
    """
    return timeline_observations(
        _REPO_ROOT, anchor_id,
        depth_before=depth_before, depth_after=depth_after,
    )


@mcp.tool()
def memory_get_observations(ids: list[int]) -> dict:
    """Layer 3 search: return full observation details for specified IDs.

    Returns complete narrative, facts, concepts, files_read, and files_modified.
    Always use for 2+ observations - single request vs N separate calls.
    """
    return get_observations(_REPO_ROOT, ids)


@mcp.tool()
def memory_start_session(project: str = "") -> dict:
    """Start a new session for tracking observations.

    Returns a session ID that can be used when recording observations.
    Only one session can be active at a time.
    """
    sid = start_session(_REPO_ROOT, project=project)
    return {"session_id": sid, "status": "active"}


@mcp.tool()
def memory_end_session(summary: str = "") -> dict:
    """End the currently active session.

    Marks the session as completed and clears the active session marker.
    Optionally records a summary of what was accomplished.
    """
    return end_session(_REPO_ROOT, summary=summary)


# ── Main ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="stdio")
