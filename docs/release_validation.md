# Release Validation

## Recommended Checks

### 1. CLI Regression

From the source repository:

```bash
python -m unittest tests.test_memory_maintain_regression -v
```

### 2. Skill Script Smoke Test

```bash
python skills/project-memory-skill/scripts/memory_maintain.py \
  --repo-root skills/project-memory-skill/example \
  status --json
```

### 3. Installer Smoke Test

```bash
python skills/project-memory-skill/tools/install_skill.py \
  --target /tmp/project-memory-skill-demo \
  --agent both
```

Then run:

```bash
python /tmp/project-memory-skill-demo/scripts/memory_maintain.py status
```

### 4. Packaging Smoke Test

```bash
python skills/project-memory-skill/tools/package_skill.py \
  --output /tmp/project-memory-skill-release \
  --force
```

## Publish Gate

Recommend publishing only after:

- docs are coherent
- example layout works
- installer works on a clean target directory
- final `LICENSE` is present in the published bundle
