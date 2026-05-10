---
name: memory-search
description: Search across all memory files for keywords. Use when the user asks about past decisions, historical context, or specific topics like "TE=7%", "风格约束", etc.
---

# Memory Search

Search across all project memory files for keywords. Scans TASKS.md, PROGRESS.md, DECISIONS.md, memory/log.md, memory/daily/*, and memory/topics/*.

## When to Use

- "上次 TE=7% 的实验结论是什么？"
- "搜索关于风格约束的历史记录"
- "之前有没有做过个股 1% 的实验"
- Any question about past decisions or historical context

## How to Run

If the MCP server `project-memory` is available, use the `memory_search` tool:

```
memory_search(query="TE=7%", limit=20)
```

Otherwise, use the Bash tool to run:

```bash
python scripts/memory_maintain.py --repo-root . search "TE=7%" --json --limit 20
```

If `scripts/memory_maintain.py` does not exist in the project root, run:

```bash
python skills/project-memory-skill/scripts/memory_maintain.py --repo-root . search "TE=7%" --json --limit 20
```

## Output

Returns a JSON object with:

- `query` — the search query
- `total_matches` — number of matches found
- `results` — array of `{file, line, text}` objects

Report the key matches to the user, grouped by file. If results are extensive, summarize the most relevant ones and offer to narrow the search.
