# Contributing

## Scope

This project focuses on file-based project memory for coding agents.

Good contributions include:

- better templates
- compatibility improvements for Claude/Codex workflows
- safer archive/lint behavior
- clearer migration docs
- cross-platform installer improvements

## Contribution Principles

- keep the core model simple
- avoid adding heavy infrastructure dependencies
- prefer Markdown-first, local-first workflows
- keep Codex and Claude support aligned when possible

## Before Opening a PR

- verify the CLI still runs in a clean repo
- keep templates generic
- avoid coupling the skill to a specific tech stack

## Testing

- run the regression tests for `memory_maintain.py`
- test `status` and `lint` in a sample repo layout
