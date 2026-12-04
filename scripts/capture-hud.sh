#!/usr/bin/env bash
# Run Claude Code with the hud mod in a detached tmux session, send one prompt,
# and render the screen from the hud line down as docs/hud.svg.
#
# Usage: scripts/capture-hud.sh [prompt]
# Needs tmux, python3 and a signed-in claude. The prompt makes one real request.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
prompt=${1:-Summarize the first line of README.md in one sentence}
session=hud-capture-$$
screen=$(mktemp)
tsconfig=$root/plugins/hud/tsconfig.json
had_tsconfig=$([ -e "$tsconfig" ] && echo 1 || echo 0)

cleanup() {
  tmux kill-session -t "$session" 2>/dev/null || true
  rm -f "$screen"
  # Claude Code writes this file each time it loads a mod; drop it unless it was there before.
  [ "$had_tsconfig" = 1 ] || rm -f "$tsconfig"
}
trap cleanup EXIT

cd "$root"
tmux new-session -d -s "$session" -x 140 -y 26 "claude --plugin-dir plugins/hud"
sleep "${STARTUP_WAIT:-8}"
tmux send-keys -t "$session" -l "$prompt"
sleep 1
tmux send-keys -t "$session" Enter
sleep "${TURN_WAIT:-25}"
tmux capture-pane -t "$session" -p -e > "$screen"

# The hud line is the one that carries the cache entry.
first=$(sed 's/\x1b\[[0-9;]*m//g' "$screen" | grep -n ' │ cache ' | head -1 | cut -d: -f1)
if [ -z "$first" ]; then
  echo "capture-hud: no hud line on the screen; raise TURN_WAIT or STARTUP_WAIT" >&2
  sed 's/\x1b\[[0-9;]*m//g' "$screen" >&2
  exit 1
fi
python3 -I "$root/scripts/ansi2svg.py" "$screen" "$root/docs/hud.svg" "$((first - 1))"
echo "wrote docs/hud.svg"
