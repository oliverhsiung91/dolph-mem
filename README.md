<div align="center">

# 🐬 Dolph-Mem

**Dolphin-Smart Memory for AI Coding Agents**

像海豚的回声定位一样，精准找回每一次会话的记忆。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg)]()
[![Zero Dependencies](https://img.shields.io/badge/Core-Zero%20Dependencies-lightgrey.svg)]()
[![GitHub Stars](https://img.shields.io/github/stars/oliverhsiung91/dolph-mem?style=social)](https://github.com/oliverhsiung91/dolph-mem)

<!-- SEO keywords: AI coding memory, Claude Code memory plugin, Codex memory, agent memory system, file-based memory, cross-agent memory, session persistence, project memory management -->

</div>

---

**English** | [中文](#中文文档)

---

## What is Dolph-Mem?

Dolph-Mem is a file-based memory system for AI coding agents (Claude Code, Codex, etc.). It records observations, searches past work, and maintains project continuity across sessions — without a vector database.

**Why "Dolph-Mem"?** Dolphins use echolocation to find things in vast oceans. Dolph-Mem does the same for your project history — pinpointing the right context across hundreds of sessions.

## Installation

### Option 1: Claude Code Plugin (Recommended)

```bash
# Add dolph-mem marketplace
claude plugin marketplace add oliverhsiung91/dolph-mem

# Install the plugin
claude plugin install dolph-mem

# Restart Claude Code — Setup hook auto-installs memory files
```

### Option 2: Manual Install

```bash
git clone https://github.com/oliverhsiung91/dolph-mem.git
python dolph-mem/tools/install_skill.py --target /path/to/your/repo --agent both
```

### Verify

```bash
python /path/to/your/repo/scripts/memory_maintain.py status
```

## Quick Start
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

## Comparison with Other Memory Systems

| | **dolph-mem** | **Codex Built-in** | **claude-mem** | **mem0** | **Zep** | **Letta/MemGPT** |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Storage** | Markdown files | `~/.codex/memories/` | SQLite + compressed | Vector DB + Graph DB | Knowledge Graph + DB | Managed server |
| **Offline** | ✅ | ✅ | ❌ (API-based) | ⚠️ (self-host only) | ❌ (server-based) | ❌ (server-based) |
| **Git-friendly** | ✅ diff/blame/revert | ❌ user directory | ❌ binary DB | ❌ | ❌ | ❌ |
| **Team sharing** | ✅ commit & share | ❌ per-user only | ❌ per-user | ⚠️ | ⚠️ | ⚠️ |
| **Zero dependencies** | ✅ stdlib only | ✅ built-in | ✅ plugin | ❌ vector DB needed | ❌ server needed | ❌ server needed |
| **Semantic search** | ✅ ChromaDB opt-in | ✅ built-in | ✅ built-in | ✅ built-in | ✅ built-in | ✅ built-in |
| **Cross-agent** | ✅ Claude + Codex + any CLI | ❌ Codex only | ⚠️ Claude Code only | ✅ universal | ✅ SDK-based | ⚠️ Letta framework |
| **Session tracking** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Hook auto-capture** | ✅ | ✅ auto-extract | ✅ | ❌ | ❌ | ❌ |
| **Human-readable** | ✅ plain Markdown | ❌ generated state | ❌ compressed SQLite | ❌ | ❌ | ❌ |
| **Setup** | Copy + install script | Enable in config | Plugin install | pip + DB config | Docker/server | Docker/server |
| **License** | MIT | Proprietary | MIT | MIT | Apache 2.0 | MIT |

### Dolph-Mem vs Codex Built-in Memory

Codex has a built-in `/memories` feature that auto-extracts context from sessions. **They're complementary, not competing:**

| | **Codex Built-in** | **Dolph-Mem** |
|---|---|---|
| Scope | Per-user preferences & habits | Per-project structured observations |
| Location | `~/.codex/memories/` (user dir) | `memory/` (project repo) |
| Generation | AI auto-extracts from threads | User records with CLI/MCP |
| Team sharing | ❌ private to each user | ✅ commit to Git, team sees it |
| Best for | "I prefer TypeScript", "always use strict mode" | "Fixed null pointer in auth module", "chose PostgreSQL over MongoDB" |

Use **both together**: Codex built-in remembers your personal style, dolph-mem records what actually happened in the project.

### When to Choose Dolph-Mem

- You want **memory that lives in Git** alongside your code
- You need **team-shared** memory — everyone sees the same project history
- You work **offline** or in air-gapped environments
- You use **multiple AI coding agents** (Claude Code, Codex, etc.)
- You want **zero infrastructure** — no database, no server, no API keys
- You need **human-readable** memory that anyone on the team can inspect

### When to Choose Others

- **Codex built-in** — Personal preferences, zero setup, Codex-only workflow
- **claude-mem** — Claude Code only, want AI-compressed memory with minimal setup
- **mem0** — Building AI apps with any LLM, need graph + vector hybrid at scale
- **Zep** — Production chatbots needing sub-200ms memory retrieval with knowledge graphs
- **Letta/MemGPT** — Long-running autonomous agents that need stateful context management

## License

MIT

---

<a id="中文文档"></a>

## 中文文档

### Dolph-Mem 是什么？

Dolph-Mem 是一个面向 AI 编程助手（Claude Code、Codex 等）的文件记忆系统。它可以记录观察、搜索历史工作、跨会话保持项目上下文 —— 无需向量数据库。

**为什么叫 Dolph-Mem？** 海豚用回声定位在浩瀚海洋中精准定位目标。Dolph-Mem 做同样的事 —— 在数百次会话的历史中精准找到你需要的上下文。

### 安装

#### 方式一：Claude Code 插件（推荐）

```bash
# 添加 dolph-mem marketplace
claude plugin marketplace add oliverhsiung91/dolph-mem

# 安装插件
claude plugin install dolph-mem

# 重启 Claude Code — Setup hook 会自动安装记忆文件
```

#### 方式二：手动安装

```bash
git clone https://github.com/oliverhsiung91/dolph-mem.git
python dolph-mem/tools/install_skill.py --target /path/to/your/repo --agent both
```

#### 验证

```bash
python /path/to/your/repo/scripts/memory_maintain.py status
```

### 快速开始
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

### 与其他记忆系统的对比

| | **dolph-mem** | **Codex 内置 Memory** | **claude-mem** | **mem0** | **Zep** | **Letta/MemGPT** |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **存储方式** | Markdown 文件 | `~/.codex/memories/` | SQLite + 压缩 | 向量DB + 图数据库 | 知识图谱 + DB | 托管服务 |
| **离线使用** | ✅ | ✅ | ❌（依赖 API） | ⚠️（需自建） | ❌（需服务器） | ❌（需服务器） |
| **Git 友好** | ✅ 可 diff/blame/revert | ❌ 用户目录 | ❌ 二进制数据库 | ❌ | ❌ | ❌ |
| **团队共享** | ✅ 提交后团队共享 | ❌ 仅限个人 | ❌ 仅限个人 | ⚠️ | ⚠️ | ⚠️ |
| **零依赖** | ✅ 仅需标准库 | ✅ 内置 | ✅ 插件安装 | ❌ 需要向量数据库 | ❌ 需要服务器 | ❌ 需要服务器 |
| **语义搜索** | ✅ ChromaDB 可选 | ✅ 内置 | ✅ 内置 | ✅ 内置 | ✅ 内置 | ✅ 内置 |
| **跨 Agent** | ✅ Claude + Codex + 任意 CLI | ❌ 仅 Codex | ⚠️ 仅 Claude Code | ✅ 通用 | ✅ SDK 接入 | ⚠️ Letta 框架 |
| **会话追踪** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Hook 自动捕获** | ✅ | ✅ 自动提取 | ✅ | ❌ | ❌ | ❌ |
| **人类可读** | ✅ 纯 Markdown | ❌ 生成状态 | ❌ 压缩 SQLite | ❌ | ❌ | ❌ |
| **安装方式** | 复制 + 安装脚本 | config.toml 启用 | 插件安装 | pip + 数据库配置 | Docker/服务器 | Docker/服务器 |
| **许可证** | MIT | 专有 | MIT | MIT | Apache 2.0 | MIT |

### Dolph-Mem vs Codex 内置 Memory

Codex 有内置的 `/memories` 功能，可以从会话中自动提取上下文。**它们是互补的，不是竞争关系：**

| | **Codex 内置** | **Dolph-Mem** |
|---|---|---|
| 范围 | 个人偏好和习惯 | 项目级结构化观察 |
| 位置 | `~/.codex/memories/`（用户目录） | `memory/`（项目仓库内） |
| 生成方式 | AI 自动从会话提取 | 用户通过 CLI/MCP 主动记录 |
| 团队共享 | ❌ 每人独立 | ✅ 提交到 Git，团队可见 |
| 适合记 | "我偏好 TypeScript"、"总是用 strict 模式" | "修复了 auth 模块空指针"、"选了 PostgreSQL 而非 MongoDB" |

**两者搭配使用**：Codex 内置记住你的个人风格，dolph-mem 记录项目中实际发生了什么。

### 什么时候选 Dolph-Mem

- 你想让记忆**随 Git 一起管理**，可以 diff、revert
- 你需要**团队共享**记忆 — 所有人看到同一份项目历史
- 你需要**离线工作**或在隔离环境中使用
- 你使用**多种 AI 编程助手**（Claude Code、Codex 等）
- 你想要**零基础设施** —— 不需要数据库、服务器或 API Key
- 你需要**人类可读**的记忆，团队任何人都能查看

### 什么时候选其他方案

- **Codex 内置** — 个人偏好记忆，零配置，仅用 Codex
- **claude-mem** — 仅用 Claude Code，需要 AI 压缩记忆、极简安装
- **mem0** — 构建多 LLM 应用，需要图+向量混合大规模存储
- **Zep** — 生产级聊天机器人，需要知识图谱和亚 200ms 检索
- **Letta/MemGPT** — 长期运行的自主 Agent，需要有状态上下文管理

### 许可证

MIT
