#!/usr/bin/env python3
"""Unit tests for project-memory-skill core functions.

Uses tempfile for isolation — no side effects on real memory files.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

# Make scripts importable
_SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(_SCRIPTS))

from memory_maintain import (
    Observation,
    Thresholds,
    append_observation,
    collect_lint_warnings,
    collect_status,
    end_session,
    get_active_session,
    parse_observations,
    search_memory,
    search_observations,
    start_session,
    _parse_yaml_frontmatter,
    _split_sections,
    _write_text,
)


def _make_repo(tmp: Path) -> Path:
    """Create a minimal repo structure in tmp dir."""
    (tmp / "memory" / "topics").mkdir(parents=True, exist_ok=True)
    (tmp / "memory" / "sessions").mkdir(parents=True, exist_ok=True)
    (tmp / "memory" / "archive").mkdir(parents=True, exist_ok=True)
    _write_text(tmp / "TASKS.md", "# Tasks\n## In Progress\n\n## Todo\n\n## Done\n")
    _write_text(tmp / "PROGRESS.md", "# Progress\n")
    _write_text(tmp / "memory" / "log.md", "# Memory Log\n")
    _write_text(tmp / "memory" / "index.md", "# Index\n")
    return tmp


class TestYamlFrontmatter(unittest.TestCase):
    """Test _parse_yaml_frontmatter with various inputs."""

    def test_simple_kv(self):
        lines = ["---", 'title: "hello"', "type: feature", "---"]
        meta, end = _parse_yaml_frontmatter(lines, 0)
        self.assertEqual(meta["title"], "hello")
        self.assertEqual(meta["type"], "feature")
        self.assertEqual(end, 4)

    def test_list_fields(self):
        lines = ["---", "facts:", '  - "fact one"', '  - "fact two"', "---"]
        meta, end = _parse_yaml_frontmatter(lines, 0)
        self.assertEqual(meta["facts"], ["fact one", "fact two"])

    def test_empty_list(self):
        lines = ["---", "facts: []", "---"]
        meta, end = _parse_yaml_frontmatter(lines, 0)
        self.assertEqual(meta["facts"], [])

    def test_inline_list(self):
        lines = ["---", 'concepts: ["a", "b"]', "---"]
        meta, end = _parse_yaml_frontmatter(lines, 0)
        self.assertEqual(meta["concepts"], ["a", "b"])

    def test_unclosed_frontmatter(self):
        lines = ["---", 'title: "orphan"']
        meta, end = _parse_yaml_frontmatter(lines, 0)
        self.assertEqual(meta["title"], "orphan")
        self.assertEqual(end, len(lines))


class TestParseObservations(unittest.TestCase):
    """Test parse_observations with structured and legacy formats."""

    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.md"
            _write_text(log, "")
            obs = parse_observations(log)
            self.assertEqual(obs, [])

    def test_header_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.md"
            _write_text(log, "# Memory Log\n")
            obs = parse_observations(log)
            self.assertEqual(obs, [])

    def test_structured_observation(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.md"
            _write_text(log, (
                "# Memory Log\n\n"
                "---\n"
                "id: 1\n"
                "type: feature\n"
                'title: "Test obs"\n'
                'session_id: ""\n'
                'timestamp: "2026-05-09T12:00:00"\n'
                "facts:\n"
                '  - "fact one"\n'
                "---\n\n"
                "Some narrative text.\n"
            ))
            obs = parse_observations(log)
            self.assertEqual(len(obs), 1)
            self.assertEqual(obs[0].id, 1)
            self.assertEqual(obs[0].type, "feature")
            self.assertEqual(obs[0].title, "Test obs")
            self.assertEqual(obs[0].facts, ["fact one"])
            self.assertIn("narrative", obs[0].narrative.lower())

    def test_legacy_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.md"
            _write_text(log, (
                "# Memory Log\n\n"
                "## [2026-05-09] setup | Initialize project\n\n"
                "- Created task index\n"
            ))
            obs = parse_observations(log)
            self.assertEqual(len(obs), 1)
            self.assertEqual(obs[0].type, "legacy")
            self.assertTrue(obs[0].id < 0)
            self.assertEqual(obs[0].title, "Initialize project")

    def test_mixed_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.md"
            _write_text(log, (
                "# Memory Log\n\n"
                "## [2026-05-08] setup | Legacy entry\n\n"
                "- Old stuff\n\n"
                "---\n"
                "id: 1\n"
                "type: feature\n"
                'title: "New entry"\n'
                'session_id: ""\n'
                'timestamp: "2026-05-09T12:00:00"\n'
                "facts: []\n"
                "---\n"
            ))
            obs = parse_observations(log)
            self.assertEqual(len(obs), 2)
            types = [o.type for o in obs]
            self.assertIn("legacy", types)
            self.assertIn("feature", types)

    def test_malformed_yaml_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.md"
            _write_text(log, (
                "# Memory Log\n\n"
                "---\n"
                "not_a_valid_obs: true\n"
                "---\n"
            ))
            obs = parse_observations(log)
            # Should not crash, may or may not parse (no id/type/title)
            self.assertIsInstance(obs, list)


class TestAppendObservation(unittest.TestCase):
    """Test append_observation writes correctly."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = _make_repo(Path(self.tmp))
        # Ensure chromadb is off for tests
        os.environ.pop("PROJECT_MEMORY_USE_CHROMADB", None)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_write_and_read(self):
        obs_id = append_observation(
            self.repo, "bugfix", "Fixed a bug",
            narrative="Root cause was X",
            facts=["fact one", "fact two"],
            concepts=["testing"],
            files_modified=["src/main.py"],
        )
        self.assertEqual(obs_id, 1)

        log_path = self.repo / "memory" / "log.md"
        obs = parse_observations(log_path)
        self.assertEqual(len(obs), 1)
        self.assertEqual(obs[0].title, "Fixed a bug")
        self.assertEqual(obs[0].facts, ["fact one", "fact two"])
        self.assertEqual(obs[0].files_modified, ["src/main.py"])

    def test_id_auto_increments(self):
        id1 = append_observation(self.repo, "feature", "First")
        id2 = append_observation(self.repo, "feature", "Second")
        self.assertEqual(id1, 1)
        self.assertEqual(id2, 2)


class TestSearch(unittest.TestCase):
    """Test search_memory and search_observations."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = _make_repo(Path(self.tmp))
        os.environ.pop("PROJECT_MEMORY_USE_CHROMADB", None)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_keyword_search_finds_match(self):
        _write_text(self.repo / "TASKS.md", "# Tasks\n## In Progress\n\n## Todo\n\n## Done\n- [x] Setup retry handler with exponential backoff\n")
        result = search_memory(self.repo, "exponential", limit=10)
        self.assertGreaterEqual(result["total_matches"], 1)

    def test_obs_search_by_type(self):
        append_observation(self.repo, "bugfix", "Bug one")
        append_observation(self.repo, "feature", "Feature one")
        result = search_observations(self.repo, "", obs_type="bugfix")
        self.assertEqual(result["total_matches"], 1)
        self.assertEqual(result["results"][0]["type_name"], "bugfix")

    def test_obs_search_empty_query(self):
        append_observation(self.repo, "feature", "Test")
        result = search_observations(self.repo, "")
        self.assertGreaterEqual(result["total_matches"], 1)

    def test_obs_search_no_results(self):
        result = search_observations(self.repo, "nonexistent_xyz")
        self.assertEqual(result["total_matches"], 0)


class TestSessionManagement(unittest.TestCase):
    """Test session lifecycle."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = _make_repo(Path(self.tmp))
        os.environ.pop("PROJECT_MEMORY_USE_CHROMADB", None)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_full_lifecycle(self):
        sid = start_session(self.repo, project="test-project")
        self.assertTrue(sid)

        active = get_active_session(self.repo)
        self.assertEqual(active, sid)

        result = end_session(self.repo, summary="Done")
        self.assertEqual(result["session_id"], sid)
        self.assertEqual(result["status"], "completed")

        active_after = get_active_session(self.repo)
        self.assertIsNone(active_after)

    def test_project_preserved(self):
        sid = start_session(self.repo, project="my-project")
        end_session(self.repo, summary="Done")

        session_file = self.repo / "memory" / "sessions" / f"{sid}.md"
        content = session_file.read_text()
        self.assertIn("my-project", content)

    def test_end_without_session(self):
        result = end_session(self.repo)
        self.assertIn("error", result)


class TestLintStatus(unittest.TestCase):
    """Test collect_status and collect_lint_warnings."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.repo = _make_repo(Path(self.tmp))
        os.environ.pop("PROJECT_MEMORY_USE_CHROMADB", None)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_status_counts(self):
        _write_text(self.repo / "TASKS.md", (
            "# Tasks\n## In Progress\n- [ ] Task A\n\n"
            "## Todo\n- [ ] Task B\n- [ ] Task C\n\n## Done\n"
        ))
        status = collect_status(self.repo, Thresholds())
        self.assertEqual(status.in_progress_count, 1)
        self.assertEqual(status.todo_count, 2)

    def test_lint_no_warnings(self):
        warnings = collect_lint_warnings(collect_status(self.repo, Thresholds()), Thresholds())
        self.assertEqual(warnings, [])


class TestSplitSections(unittest.TestCase):
    """Test _split_sections helper."""

    def test_basic_sections(self):
        lines = ["## In Progress", "- [ ] Task A", "", "## Todo", "- [ ] Task B"]
        sections = _split_sections(lines)
        self.assertIn("In Progress", sections)
        self.assertIn("Todo", sections)

    def test_empty_input(self):
        sections = _split_sections([])
        self.assertEqual(sections, {})


if __name__ == "__main__":
    unittest.main()
