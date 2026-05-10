# Memory Log

## Structured Observation Format (YAML frontmatter)

Each entry should use YAML frontmatter for machine-readable metadata:

````markdown
---
date: YYYY-MM-DD
category: decision|finding|task|bug|design|note
title: Short descriptive title
tags: [optional, tags]
status: active|resolved|superseded
---

- Key point or summary
- Context or rationale
- Next steps or outcome
````

## Backward-Compatible Legacy Format

Entries using the older heading format are still valid:

```markdown
## [YYYY-MM-DD] category | Short descriptive title

- Key point or summary
- Next steps
```
