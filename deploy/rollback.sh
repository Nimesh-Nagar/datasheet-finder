#!/usr/bin/env bash
# Silivance rollback: switch the live version back to an earlier release folder.
#
# Usage (as the deploy user):
#   rollback.sh --list            show releases, the live one marked with *
#   rollback.sh                   go back to the release just before the live one
#   rollback.sh <release-folder>  go to a specific release, e.g. 20270105-143000-a1b2c3d
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/silivance}"
SERVICE="${SERVICE:-silivance}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8000/api/health}"
SYSTEMCTL="${SYSTEMCTL:-sudo /usr/bin/systemctl}"

log() { echo "[rollback $(date -u +%H:%M:%S)] $*"; }
LIVE="$(basename "$(readlink -f "$APP_DIR/current")")"
RELEASES="$(ls -1 "$APP_DIR/releases" | grep -v '^\.' | sort -r)"

if [[ "${1:-}" == "--list" ]]; then
  while read -r r; do
    mark=" "; [[ "$r" == "$LIVE" ]] && mark="*"
    echo "$mark $r  $(cat "$APP_DIR/releases/$r/REVISION" 2>/dev/null)"
  done <<< "$RELEASES"
  exit 0
fi

if [[ -n "${1:-}" ]]; then
  TARGET="$1"
else
  TARGET="$(awk -v live="$LIVE" '$0 < live { print; exit }' <<< "$RELEASES")"   # newest one older than live
fi
[[ -n "$TARGET" && -d "$APP_DIR/releases/$TARGET" ]] || { echo "No such release: '${TARGET}'. Try --list." >&2; exit 1; }
[[ "$TARGET" == "$LIVE" ]] && { echo "$TARGET is already live." >&2; exit 0; }

log "Switching $LIVE -> $TARGET"
ln -sfn "$APP_DIR/releases/$TARGET" "$APP_DIR/current.new"
mv -Tf "$APP_DIR/current.new" "$APP_DIR/current"
$SYSTEMCTL restart "$SERVICE"

for _ in $(seq 1 30); do
  if curl -fsS --max-time 2 "$HEALTH_URL" >/dev/null 2>&1; then log "Healthy. Live: $TARGET"; exit 0; fi
  sleep 1
done
log "Not healthy after the switch: run 'journalctl -u $SERVICE -n 100'"
exit 1
