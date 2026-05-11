#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="/usr/local/bin/deadlines"

echo "Installing deadlines..."
sudo ln -sf "$SCRIPT_DIR/deadlines.py" "$TARGET"
sudo chmod +x "$TARGET"
echo "Done. Try: deadlines --help"
