#!/bin/bash
# Move to the directory containing this script (Finder opens .command files in $HOME by default)
cd "$(dirname "$0")" || exit 1

# Set window title and clear screen if in an interactive terminal
if [ -t 1 ] && [ -n "$TERM" ]; then
    printf '\033]0;PDF Chomper\007'
    clear
fi

# Prefer local .venv if present, otherwise fall back to system python3
if [ -x "./.venv/bin/python" ]; then
    "./.venv/bin/python" pdf_chomper.py "$@"
else
    python3 pdf_chomper.py "$@"
fi

# Keep the window open so the user can inspect the summary
echo ""
read -r -p "Press [Enter] to close..."
