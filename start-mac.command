#!/bin/bash
# Double-click on macOS (or run: bash start-mac.command on Linux)
cd "$(dirname "$0")" || exit 1

if ! command -v uv >/dev/null 2>&1; then
  export PATH="$HOME/.local/bin:$PATH"
fi
if ! command -v uv >/dev/null 2>&1; then
  echo "First start: installing the helper tool 'uv' (one time only)..."
  curl -LsSf https://astral.sh/uv/install.sh | sh || { echo "Could not install uv. Check your internet."; read -r -p "Press Enter to close"; exit 1; }
  export PATH="$HOME/.local/bin:$PATH"
fi

echo "Starting My Brain. The first start downloads Python and takes 1-3 minutes..."
uv run --no-project --python 3.12 --with-requirements backend/requirements.txt python scripts/run_local.py
echo "My Brain stopped."
read -r -p "Press Enter to close"
