# Project Memory Skill

File-based memory that survives across agent sessions. Record observations, search past work, and maintain project continuity without a vector database.

Works with both **Claude Code** and **Codex** agents sharing the same memory files.

## Quick Start

```bash
# Install into a project repo
python skills/project-memory-skill/tools/install_skill.py --target /path/to/repo --agent both

# Check memory state
python /path/to/repo/scripts/memory_maintain.py status

# Record an observation
python /path/to/repo/scripts/memory_maintain.py observe --type feature --title "Add streaming parser"

# Search past observations
python /path/to/repo/scripts/memory_maintain.py search-obs "parser refactor"
```

## What Problem This Solves

Long-running agent-assisted projects break down in predictable ways:

- Active context gets bloated
- Important decisions disappear into chat history
- Tasks spread across disconnected sessions
- Agents lose continuity after a restart

This skill gives you a local-first, Markdown-native memory workflow that keeps work resumable without heavy infrastructure.

## Structured Observations

Observations are the core data unit. Each has a type, title, narrative, and optional metadata (facts, concepts, file references). They are stored as YAML frontmatter blocks in `memory/log.md`:

```markdown
---
id: 42
type: feature
title: "Add streaming parser for large files"
session_id: "2026-05-08_143000"
timestamp: "2026-05-08T14:35:00"
facts:
  - "Parser handles files over 1GB without loading into memory"
concepts:
  - "streaming"
  - "memory efficiency"
files_read:
  - "src/parser.py"
files_modified:
  - "src/streaming_parser.py"
---

Implemented a streaming variant of the base parser that processes
records in fixed-size chunks instead of loading the full file.
---

```

### Six Observation Types

| Type | Emoji | Use When |
|------|-------|----------|
| `feature` | :purple_circle: | New capability added |
| `bugfix` | :red_circle: | Bug found and fixed |
| `discovery` | :blue_circle: | Something learned about the codebase |
| `decision` | :balance_scale: | Architectural or design choice made |
| `change` | :white_check_mark: | General modification |
| `refactor` | :arrows_counterclockwise: | Code restructured without behavior change |

## 3-Layer Search Workflow

Searching observations uses a token-efficient 3-layer pattern to avoid loading full details for irrelevant results:

**Layer 1: `search-obs`** -- Returns a compact index (~50 tokens per result) with ID, type emoji, title, and timestamp. Use this to find candidate IDs.

```bash
python scripts/memory_maintain.py search-obs "parser" --limit 10
```

**Layer 2: `timeline`** -- Given an anchor ID, returns observations before and after it with short summaries. Use this to understand context around a result.

```bash
python scripts/memory_maintain.py timeline 42 --before 3 --after 3
```

**Layer 3: `get-obs`** -- Returns full observation details (narrative, facts, concepts, file lists) for specific IDs. Only call this for the filtered results you actually need.

```bash
python scripts/memory_maintain.py get-obs 42 43 45
```

With ChromaDB enabled, Layer 1 uses semantic vector search. Without it, all layers fall back to keyword matching against `memory/log.md`.

## Session Management

Sessions track which observations belong to the same working period.

```bash
# Start a session (returns session ID like 2026-05-08_143000)
python scripts/memory_maintain.py session start --project "my-project"

# Active session is stored in memory/.active_session
# All observations recorded during the session carry the session_id

# End the session (counts observations, writes summary)
python scripts/memory_maintain.py session end --summary "Completed streaming parser feature"
```

Only one session can be active at a time. Session metadata is stored in `memory/sessions/YYYY-MM-DD_HHMMSS.md`.

## Hook Auto-Capture

Three hooks integrate with Claude Code's lifecycle:

| Hook | Trigger | Behavior |
|------|---------|----------|
| **SessionStart** | Agent startup, clear, or compact | Starts a new session automatically |
| **PostToolUse** | After any Write/Edit/MultiEdit | Records a `change` observation for the modified file (5-second throttle) |
| **Stop** | Agent session ends | Ends the active session and writes a summary |

Hooks are configured in `plugin/hooks/hooks.json`. The PostToolUse hook only captures when an active session exists, so it does not create noise in unsessioned workflows.

## 12 MCP Tools

The MCP server (`plugin/mcp_server.py`) exposes these tools for Claude Code:

**Legacy tools:**

| Tool | Purpose |
|------|---------|
| `memory_status` | Task counts, log sizes, topic health, warnings |
| `memory_lint` | Hygiene checks: oversized files, orphans, missing next steps |
| `memory_done` | Append session summary to log, optionally archive |
| `memory_archive` | Rotate log or done items past thresholds |
| `memory_next` | Suggest next task from TASKS.md |
| `memory_search` | Keyword search across all memory files |

**Observation tools:**

| Tool | Layer | Purpose |
|------|-------|---------|
| `memory_observe` | Write | Record a structured observation |
| `memory_search_observations` | 1 | Search observation index (~50 tokens each) |
| `memory_timeline` | 2 | Context window around an anchor ID |
| `memory_get_observations` | 3 | Full details for specific IDs |
| `memory_start_session` | Session | Begin a new tracked session |
| `memory_end_session` | Session | End active session with summary |

## CLI Commands

All commands go through `scripts/memory_maintain.py`:

**Legacy commands:**

```
status              Print memory state summary
lint                Check for hygiene warnings
done                Append session log entry
archive             Rotate log or tasks when thresholds exceeded
next                Suggest next task to work on
search <query>      Keyword search across memory files
```

**Observation commands:**

```
observe             Record a structured observation
search-obs <query>  Layer 1: search observation index
timeline <id>       Layer 2: context around an observation
get-obs <ids...>    Layer 3: full observation details
session start       Start a new session
session end         End the active session
session status      Show the current active session
```

All commands accept `--json` for machine-readable output.

### Observe example

```bash
python scripts/memory_maintain.py observe \
  --type feature \
  --title "Add retry logic for API calls" \
  --narrative "Implemented exponential backoff with jitter" \
  --fact "Max 3 retries before hard failure" \
  --concept "resilience" \
  --file-read "src/api_client.py" \
  --file-modified "src/retry.py"
```

## ChromaDB Semantic Search (Opt-In)

By default, observation search uses keyword matching against `memory/log.md`. For semantic search, enable ChromaDB:

```bash
export PROJECT_MEMORY_USE_CHROMADB=1
pip install chromadb>=0.4.0
```

When enabled:

- Observations are stored in both `memory/log.md` (for Git visibility) and ChromaDB (for vector search)
- `search-obs` uses embedding-based similarity, with keyword fallback if semantic returns nothing
- Uses the `all-MiniLM-L6-v2` model (runs fully locally, no API key needed)
- ChromaDB data lives in `memory/observations/`

Without ChromaDB, all search operations fall back to keyword matching. Zero data loss.

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `PROJECT_MEMORY_ROOT` | Current working directory | Root of the project repo |
| `PROJECT_MEMORY_USE_CHROMADB` | unset (disabled) | Set to `1` to enable ChromaDB |

Threshold defaults (configurable via CLI flags):

| Threshold | Default | Meaning |
|-----------|---------|---------|
| `--in-progress-max` | 5 | Warn if In Progress tasks exceed this |
| `--done-archive-threshold` | 8 | Archive completed tasks when count exceeds this |
| `--log-max-lines` | 200 | Archive log when line count exceeds this |
| `--progress-max-lines` | 120 | Warn if PROGRESS.md exceeds this |
| `--topic-max-lines` | 250 | Warn if any topic page exceeds this |

## Repository Layout

```
TASKS.md                          # Active task index
PROGRESS.md                       # Long-running progress notes
DECISIONS.md                      # Architectural decisions
ERROR_LOG.md                      # Error log
memory/
  index.md                        # Topic index
  log.md                          # Observation log (YAML frontmatter)
  .active_session                 # Current session marker
  .last_capture                   # Hook throttle timestamp
  sessions/
    YYYY-MM-DD_HHMMSS.md          # Session metadata
  daily/
    YYYY-MM-DD.md                 # Daily session notes
  topics/
    *.md                          # Compiled topic pages
  observations/                   # ChromaDB storage (opt-in)
  archive/
    memory_log_YYYY_MM.md         # Archived log entries
    tasks_done_YYYY_QN.md         # Archived completed tasks
scripts/
  memory_maintain.py              # CLI entry point
  obs_store.py                    # ChromaDB observation store
tools/
  install_skill.py                # Project installer
  package_skill.py                # Packaging utility
  slash.py                        # Slash command router
plugin/
  mcp_server.py                   # MCP server for Claude Code
  start_mcp.sh                    # MCP launcher
  hooks/                          # Auto-capture hooks
    hooks.json
    post_tool_use.py
    stop.py
```

## Zero External Dependencies

By default, the CLI and observation system require only Python standard library. No pip install needed.

- **ChromaDB** is opt-in (`PROJECT_MEMORY_USE_CHROMADB=1`); without it, all features work with file-based keyword search
- **MCP server** requires `mcp>=1.0.0` (only needed for Claude Code tool integration)
- The core `memory_maintain.py` CLI has zero third-party dependencies

## Cross-Agent Support

The same memory files can be shared across agents:

- **Claude Code** -- MCP tools via `plugin/mcp_server.py`, auto-capture hooks, instructions via `CLAUDE.md`
- **Codex** -- Codex-native adaptor via `.agents/skills/.../SKILL.md`, instructions via `AGENTS.md`
- **Any agent** -- Direct CLI usage of `scripts/memory_maintain.py`

## Why File-Based Instead of RAG-First?

This project intentionally uses local Markdown files with optional ChromaDB, rather than a database-first design.

Benefits of the file-based default:

- **Git-friendly** -- diff, blame, and revert memory alongside code
- **Inspectable** -- open in any editor, no special tooling needed
- **Offline** -- works without network or services running
- **Portable** -- copy the `memory/` directory to share context between repos
- **Agent-readable** -- any LLM can read Markdown without extra infrastructure
- **Upgrade path** -- ChromaDB semantic search is an additive opt-in, not a replacement

The observation log uses YAML frontmatter in `memory/log.md`, so it remains human-readable and Git-diffable while being machine-parseable. When ChromaDB is enabled, it mirrors the data for vector search but the Markdown file remains the canonical source of truth.

## License

MIT. See `LICENSE`.
