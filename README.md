<div align="center">

# 🐬 Dolph-Mem

**Dolphin-Smart Memory for AI Coding Agents**

像海豚的回声定位一样，精准找回每一次会话的记忆。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg)]()
[![Zero Dependencies](https://img.shields.io/badge/Core-Zero%20Dependencies-lightgrey.svg)]()

</div>

---

**English** | [中文](#中文文档)

---

## What is Dolph-Mem?

Dolph-Mem is a file-based memory system for AI coding agents (Claude Code, Codex, etc.). It records observations, searches past work, and maintains project continuity across sessions — without a vector database.

**Why "Dolph-Mem"?** Dolphins use echolocation to find things in vast oceans. Dolph-Mem does the same for your project history — pinpointing the right context across hundreds of sessions.

## Quick Start

```bash
# Install into your project
python tools/install_skill.py --target /path/to/your/repo --agent both

# Check memory state
python /path/to/your/repo/scripts/memory_maintain.py status

# Record an observation
python /path/to/your/repo/scripts/memory_maintain.py observe \
  --type feature \
  --title "Add streaming parser"

# Search past observations
python /path/to/your/repo/scripts/memory_maintain.py search-obs "parser"
```

## Key Features

| Feature | Description |
|---------|-------------|
| **Structured Observations** | 6 types: feature, bugfix, discovery, decision, change, refactor |
| **3-Layer Search** | Token-efficient: index → timeline → full details |
| **Session Tracking** | Auto-start/end sessions, group observations by work period |
| **Hook Auto-Capture** | Automatically records file changes during sessions |
| **12 MCP Tools** | Full Claude Code integration via MCP server |
| **Cross-Agent** | Works with Claude Code, Codex, and any CLI agent |
| **ChromaDB Opt-In** | Semantic vector search when you need it, keyword search by default |
| **Zero Dependencies** | Core CLI requires only Python standard library |

## Observation Types

| Type | Emoji | Use When |
|------|-------|----------|
| `feature` | 🟣 | New capability added |
| `bugfix` | 🔴 | Bug found and fixed |
| `discovery` | 🔵 | Something learned about the codebase |
| `decision` | ⚖️ | Architectural or design choice made |
| `change` | ✅ | General modification |
| `refactor` | 🔄 | Code restructured without behavior change |

## 3-Layer Search

Token-efficient search that avoids loading irrelevant data:

```
Layer 1: search-obs "parser"     → Compact index with IDs (~50 tokens each)
Layer 2: timeline 42             → Context window around an anchor
Layer 3: get-obs 42 43 45        → Full details for filtered IDs
```

## Session Management

```bash
# Start session → all observations get tagged with session_id
python scripts/memory_maintain.py session start --project "my-project"

# End session → writes summary, counts observations
python scripts/memory_maintain.py session end --summary "Completed parser feature"
```

## Cross-Agent Support

| Agent | Integration |
|-------|-------------|
| **Claude Code** | MCP tools via `plugin/mcp_server.py`, auto-capture hooks, `CLAUDE.md` |
| **Codex** | Native adaptor via `.agents/skills/.../SKILL.md`, `AGENTS.md` |
| **Any agent** | Direct CLI: `python scripts/memory_maintain.py` |

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `PROJECT_MEMORY_ROOT` | Current directory | Root of the project repo |
| `PROJECT_MEMORY_USE_CHROMADB` | disabled | Set `1` to enable semantic search |

## Repository Layout

```
memory/
  log.md              # Observation log (YAML frontmatter)
  sessions/           # Session metadata
  topics/             # Compiled topic pages
scripts/
  memory_maintain.py  # CLI entry point
plugin/
  mcp_server.py       # MCP server for Claude Code
  hooks/              # Auto-capture hooks
tools/
  install_skill.py    # Project installer
templates/            # CLAUDE.md, AGENTS.md, config templates
```

## Why File-Based?

- **Git-friendly** — diff, blame, revert memory alongside code
- **Inspectable** — open in any editor, no special tooling
- **Offline** — works without network or services
- **Portable** — copy `memory/` to share context between repos

## License

MIT

---

<a id="中文文档"></a>

## 中文文档

### Dolph-Mem 是什么？

Dolph-Mem 是一个面向 AI 编程助手（Claude Code、Codex 等）的文件记忆系统。它可以记录观察、搜索历史工作、跨会话保持项目上下文 —— 无需向量数据库。

**为什么叫 Dolph-Mem？** 海豚用回声定位在浩瀚海洋中精准定位目标。Dolph-Mem 做同样的事 —— 在数百次会话的历史中精准找到你需要的上下文。

### 快速开始

```bash
# 安装到你的项目
python tools/install_skill.py --target /path/to/your/repo --agent both

# 查看记忆状态
python /path/to/your/repo/scripts/memory_maintain.py status

# 记录一条观察
python /path/to/your/repo/scripts/memory_maintain.py observe \
  --type feature \
  --title "添加流式解析器"

# 搜索历史观察
python /path/to/your/repo/scripts/memory_maintain.py search-obs "解析器"
```

### 核心特性

| 特性 | 说明 |
|------|------|
| **结构化观察** | 6 种类型：功能、修复、发现、决策、变更、重构 |
| **三层搜索** | 省Token设计：索引 → 时间线 → 完整详情 |
| **会话追踪** | 自动开始/结束会话，按工作周期归组观察 |
| **Hook 自动捕获** | 会话期间自动记录文件修改 |
| **12 个 MCP 工具** | 通过 MCP 服务器完整集成 Claude Code |
| **跨 Agent** | 支持 Claude Code、Codex 和任意 CLI agent |
| **ChromaDB 可选** | 需要时启用语义向量搜索，默认关键词搜索 |
| **零依赖** | 核心 CLI 仅需 Python 标准库 |

### 观察类型

| 类型 | 图标 | 使用场景 |
|------|------|----------|
| `feature` | 🟣 | 新增功能 |
| `bugfix` | 🔴 | 发现并修复 bug |
| `discovery` | 🔵 | 对代码库的新发现 |
| `decision` | ⚖️ | 架构或设计决策 |
| `change` | ✅ | 一般性修改 |
| `refactor` | 🔄 | 不改变行为的代码重构 |

### 三层搜索

省 Token 的高效搜索，避免加载无关数据：

```
第一层: search-obs "解析器"    → 紧凑索引，每条约 50 tokens
第二层: timeline 42           → 锚点前后的上下文窗口
第三层: get-obs 42 43 45      → 筛选后 ID 的完整详情
```

### 跨 Agent 支持

| Agent | 集成方式 |
|-------|----------|
| **Claude Code** | MCP 工具 + 自动捕获 Hook + `CLAUDE.md` |
| **Codex** | 原生适配器 + `AGENTS.md` |
| **任意 Agent** | 直接 CLI：`python scripts/memory_maintain.py` |

### 配置

| 变量 | 默认值 | 用途 |
|------|--------|------|
| `PROJECT_MEMORY_ROOT` | 当前目录 | 项目仓库根路径 |
| `PROJECT_MEMORY_USE_CHROMADB` | 未启用 | 设为 `1` 启用语义搜索 |

### 为什么选择文件存储？

- **Git 友好** — 可 diff、blame、revert，随代码一起管理
- **可检查** — 任何编辑器都能打开，无需特殊工具
- **离线可用** — 无需网络或后台服务
- **可移植** — 复制 `memory/` 目录即可在仓库间共享上下文

### 许可证

MIT
