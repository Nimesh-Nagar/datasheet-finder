#!/usr/bin/env bash
# Silivance deploy: install one exact version, switch to it, check health, roll back if unhealthy.
#
# Usage (as the deploy user):  deploy.sh <git ref>      e.g. deploy.sh v0.1.0   or a full commit SHA
#
# Layout:  /opt/silivance/releases/<UTC time>-<short sha>/   one folder per version (code + .venv)
#          /opt/silivance/current -> releases/...             the live version (a symlink)
#          /opt/silivance/shared/.env                         secrets, shared by all releases
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/silivance}"
REPO_URL="${REPO_URL:-https://github.com/Nimesh-Nagar/datasheet-finder.git}"
SERVICE="${SERVICE:-silivance}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8000/api/health}"
KEEP_RELEASES="${KEEP_RELEASES:-5}"
SYSTEMCTL="${SYSTEMCTL:-sudo /usr/bin/systemctl}"   # must match the sudoers rule exactly

REF="${1:?usage: deploy.sh <tag or full commit sha>}"
[[ "$REF" =~ ^[A-Za-z0-9._/-]+$ ]] || { echo "Refusing odd ref: $REF" >&2; exit 2; }

log() { echo "[deploy $(date -u +%H:%M:%S)] $*"; }

switch_to() {                      # atomic: build the new symlink, then rename it over the old one
  ln -sfn "$1" "$APP_DIR/current.new"
  mv -Tf "$APP_DIR/current.new" "$APP_DIR/current"
}

healthy() {                        # up to 30 s for the app to answer 200 on /api/health
  for _ in $(seq 1 30); do
    curl -fsS --max-time 2 "$HEALTH_URL" >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

PREVIOUS="$(readlink -f "$APP_DIR/current" 2>/dev/null || true)"
TMP="$APP_DIR/releases/.incoming-$$"
SWITCHED=0
RELEASE=""

# If anything fails before the switch, remove the half-built release. The live version is untouched.
cleanup() {
  local rc=$?
  if [[ $rc -ne 0 && $SWITCHED -eq 0 ]]; then
    log "Failed before switching; live version unchanged. Removing the incomplete release."
    rm -rf -- "$TMP" ${RELEASE:+"$RELEASE"}
  fi
}
trap cleanup EXIT

# 1. Fetch exactly this version (code only, no git history)
log "Fetching $REF"
mkdir -p "$TMP"
git -C "$TMP" init -q
git -C "$TMP" remote add origin "$REPO_URL"
git -C "$TMP" fetch -q --depth 1 origin "$REF"
git -C "$TMP" checkout -q --detach FETCH_HEAD
SHA="$(git -C "$TMP" rev-parse HEAD)"
rm -rf -- "$TMP/.git"
echo "$SHA" > "$TMP/REVISION"

RELEASE="$APP_DIR/releases/$(date -u +%Y%m%d-%H%M%S)-${SHA:0:7}"
mv -T "$TMP" "$RELEASE"
log "Release folder: $RELEASE ($SHA)"

# 2. Its own virtual environment: rollback never needs a reinstall
log "Installing dependencies"
python3 -m venv "$RELEASE/backend/.venv"
"$RELEASE/backend/.venv/bin/pip" install -q --disable-pip-version-check -r "$RELEASE/backend/requirements.txt"
"$RELEASE/backend/.venv/bin/python" -m compileall -q "$RELEASE/backend/app"   # the app user may not write .pyc files

# 3. Shared secrets
ln -s "$APP_DIR/shared/.env" "$RELEASE/.env"

# 4. Smoke test BEFORE going live: the app imports and its settings load
log "Smoke test"
( cd "$RELEASE/backend" && .venv/bin/python -c "import app.main; from app.config import get_settings; get_settings()" )

# 5. Go live
log "Switching to the new release"
switch_to "$RELEASE"
SWITCHED=1
$SYSTEMCTL restart "$SERVICE"

# 6. Health check, with automatic rollback
if healthy; then
  log "Healthy. Live: $SHA"
else
  log "Health check FAILED for $SHA"
  if [[ -n "$PREVIOUS" && -d "$PREVIOUS" ]]; then
    log "Rolling back to $(basename "$PREVIOUS")"
    switch_to "$PREVIOUS"
    $SYSTEMCTL restart "$SERVICE"
    if healthy; then log "Rollback healthy."; else log "Rollback ALSO unhealthy: run 'journalctl -u $SERVICE -n 100'"; fi
  else
    log "No previous release to roll back to."
  fi
  exit 1
fi

# 7. Keep the newest N releases (never the live one)
LIVE="$(readlink -f "$APP_DIR/current")"
ls -1 "$APP_DIR/releases" | grep -v '^\.' | sort -r | tail -n +$((KEEP_RELEASES + 1)) | while read -r old; do
  [[ "$APP_DIR/releases/$old" == "$LIVE" ]] && continue
  log "Removing old release $old"
  rm -rf -- "${APP_DIR:?}/releases/$old"
done
