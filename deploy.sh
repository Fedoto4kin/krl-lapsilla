#!/usr/bin/env bash
# Локальный деплой kiza.karielankieleh.ru: push -> SSH -> upgrade.sh на karielan-hub.
#
# Запуск из корня репозитория:
#   ./deploy.sh
#   ./deploy.sh --no-push
#   ./deploy.sh --skip-frontend
#   ./deploy.sh --skip-backend
#   ./deploy.sh --no-npm-install
#
# Env:
#   KIZA_SSH=krl@karielan-hub
#   KIZA_REMOTE_DIR=~/krl-lapsilla
#   KIZA_URL=https://kiza.karielankieleh.ru

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

SSH_TARGET="${KIZA_SSH:-krl@karielan-hub}"
REMOTE_DIR="${KIZA_REMOTE_DIR:-~/krl-lapsilla}"
SITE_URL="${KIZA_URL:-https://kiza.karielankieleh.ru}"
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10)

DO_PUSH=1
UPGRADE_ARGS=()

usage() {
  sed -n '2,14p' "$0" | sed 's/^# \?//'
  exit "${1:-0}"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage 0 ;;
    --no-push) DO_PUSH=0; shift ;;
    --skip-frontend|--skip-backend|--no-npm-install)
      UPGRADE_ARGS+=("$1"); shift ;;
    *)
      echo "Неизвестный аргумент: $1" >&2
      usage 1
      ;;
  esac
done

if [[ "$DO_PUSH" -eq 1 ]]; then
  BRANCH="$(git rev-parse --abbrev-ref HEAD)"
  if [[ "$BRANCH" != "main" ]]; then
    echo "Текущая ветка '${BRANCH}', а прод деплоится с 'main'." >&2
    echo "Переключитесь на main (или запустите с --no-push)." >&2
    exit 1
  fi
  echo "=== git push origin ${BRANCH} ==="
  git push origin "$BRANCH"
else
  echo "=== git push пропущен (--no-push) ==="
fi

REMOTE_UPGRADE="./upgrade.sh"
if [[ ${#UPGRADE_ARGS[@]} -gt 0 ]]; then
  printf -v _q '%q ' "${UPGRADE_ARGS[@]}"
  REMOTE_UPGRADE+=" ${_q}"
fi

echo "=== SSH ${SSH_TARGET} -> ${REMOTE_DIR} ==="
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" bash -s <<REMOTE
set -euo pipefail
cd ${REMOTE_DIR}
echo "=== remote: \$(pwd) as \$(whoami)@\$(hostname) ==="
${REMOTE_UPGRADE}
REMOTE

echo "=== smoke ==="
curl -sI "${SITE_URL}/" | head -5
curl -sS "${SITE_URL}/api/play-mode"
echo ""
echo "=== Deploy OK ==="
