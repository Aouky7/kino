#!/usr/bin/env bash
# Clone or fast-forward the sibling kino-market checkout that holds plugins-src.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
TARGET="${1:-${KINO_MARKET_DIR:-$(dirname "$ROOT")/kino-market}}"
REPO_URL="${KINO_MARKET_REPO_URL:-https://github.com/Aouky7/kino-market.git}"
if [ -d "$TARGET/.git" ]; then
  git -C "$TARGET" fetch origin main
  git -C "$TARGET" checkout main
  git -C "$TARGET" pull --ff-only origin main
else
  git clone --branch main --single-branch "$REPO_URL" "$TARGET"
fi
test -d "$TARGET/plugins-src/ext" && test -d "$TARGET/plugins-src/player-mpv" || {
  echo "plugins-src incomplete in $TARGET" >&2
  exit 1
}
echo "Plugin sources ready: $TARGET/plugins-src"
