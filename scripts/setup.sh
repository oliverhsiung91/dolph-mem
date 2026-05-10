#!/usr/bin/env bash
# dolph-mem setup script
# Runs on first install to initialize memory files in the project
set -e

REPO_ROOT="${PROJECT_MEMORY_ROOT:-.}"
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-$(dirname "$0")/..}"

echo "🐬 Setting up dolph-mem..."

# Check Python3
if ! command -v python3 &>/dev/null; then
  echo "⚠️  python3 not found. Install Python 3.10+ to use dolph-mem."
  exit 0
fi

# Install skill files into project
SCRIPT="$PLUGIN_ROOT/../tools/install_skill.py"
if [ -f "$SCRIPT" ]; then
  python3 "$SCRIPT" --target "$REPO_ROOT" --agent both 2>/dev/null && \
    echo "✅ dolph-mem installed successfully" || \
    echo "⚠️  Setup completed with warnings"
else
  echo "ℹ️  install_skill.py not found at $SCRIPT"
  echo "   Run manually: python3 tools/install_skill.py --target /path/to/repo"
fi
