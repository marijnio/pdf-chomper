#!/bin/bash
# Move to the directory containing this script (Finder opens .command files in $HOME by default)
cd "$(dirname "$0")" || exit 1

# Ensure Homebrew and standard PATHs are accessible
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# Clear terminal screen if in an interactive terminal
if [ -t 1 ] && [ -n "$TERM" ]; then
    clear
fi

# Run the Python compressor
python3 compress_pdf.py "$@"

# Keep the window open so the user can inspect the compression summary
echo ""
read -r -p "Press [Enter] to close this window..."
