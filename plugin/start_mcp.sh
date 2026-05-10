#!/usr/bin/env bash
# Wrapper script to launch project-memory MCP server with the correct Python.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Strategy: find venv by walking up from script dir, then fall back to system python3
_dir="$SCRIPT_DIR"
while [ "$_dir" != "/" ]; do
    for venv_name in venv .venv; do
        _python="$_dir/$venv_name/bin/python"
        if [ -x "$_python" ] && "$_python" -c "import mcp" 2>/dev/null; then
            exec "$_python" "$SCRIPT_DIR/mcp_server.py"
        fi
    done
    _dir="$(dirname "$_dir")"
done

if command -v python3 &>/dev/null && python3 -c "import mcp" 2>/dev/null; then
    exec python3 "$SCRIPT_DIR/mcp_server.py"
fi

echo "project-memory MCP: No Python with 'mcp' package found." >&2
echo "Install with: pip install mcp  (or venv/bin/pip install mcp)" >&2
exit 1
