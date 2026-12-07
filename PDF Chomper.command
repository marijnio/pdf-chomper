#!/bin/bash
# Move to the directory containing this script (Finder opens .command files in $HOME by default)
cd "$(dirname "$0")" || exit 1

# Ensure Homebrew and standard PATHs are accessible
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# Set window title and clear screen if in an interactive terminal
if [ -t 1 ] && [ -n "$TERM" ]; then
    printf '\033]0;PDF Chomper\007'
    clear
fi

# Run PDF Chomper
python3 pdf_chomper.py "$@"

# Keep the window open so the user can inspect the summary
echo ""
read -r -p "Press [Enter] to close..."
