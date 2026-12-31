#!/usr/bin/env bash
# editsctl installer — https://github.com/barkleesanders/editsctl
# Installs the single-file CLI to ~/.local/bin/editsctl. No sudo, no deps
# beyond python3 (ships with macOS). Safe to re-run; overwrites in place.
set -euo pipefail

REPO_RAW="https://raw.githubusercontent.com/barkleesanders/editsctl/main"
DEST_DIR="${EDITSCTL_INSTALL_DIR:-$HOME/.local/bin}"
DEST="$DEST_DIR/editsctl"

command -v python3 >/dev/null 2>&1 || { echo "error: python3 not found (install Xcode Command Line Tools: xcode-select --install)" >&2; exit 1; }
command -v curl >/dev/null 2>&1 || { echo "error: curl not found" >&2; exit 1; }

mkdir -p "$DEST_DIR"
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
curl -fsSL "$REPO_RAW/editsctl" -o "$tmp"
head -1 "$tmp" | grep -q "python3" || { echo "error: downloaded file doesn't look like editsctl; aborting" >&2; exit 1; }
chmod +x "$tmp"
mv "$tmp" "$DEST"
trap - EXIT

echo "installed: $DEST"
case ":$PATH:" in
  *":$DEST_DIR:"*) ;;
  *) echo "note: $DEST_DIR is not on your PATH — add this to your shell profile:"
     echo "  export PATH=\"$DEST_DIR:\$PATH\"" ;;
esac

cat <<'NEXT'

Next steps:
  1. Install Edits for Mac (free): https://www.instagram.com/edits/ or the Mac App Store.
     Sign in with your Instagram account (Edits can show a login code you
     enter at instagram.com/activate_device/edits — no password typing).
  2. In Edits: Settings -> Automation -> Enable Automation Server.
     Copy the token it shows.
  3. Save the token (never paste it in chat or commit it):
       mkdir -p ~/.config/edits-control
       pbpaste > ~/.config/edits-control/token   # after copying the token
       chmod 600 ~/.config/edits-control/token
     (or set EDITS_TOKEN in your environment instead)
  4. Verify:  editsctl doctor
NEXT
