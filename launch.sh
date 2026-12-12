#!/usr/bin/env bash
# Forward the selection to run.py, which validates reps 1–5 (board 1–2).
set -eo pipefail
cd "$(dirname "$(realpath "$0")")"
exec 9<../ab-eval-griffe/.e5/locks/launch
flock -n 9 || { echo "Another eval launch is active" >&2; exit 3; }
if pgrep -f '[p]ython[^ ]* ([^ ]*/)?scripts/e5_agent_smoke.py' >/dev/null; then
    echo "An E5 smoke client is active" >&2; exit 3
fi
source /workspace/tools/ab-env.sh
export PYTHONDONTWRITEBYTECODE=1 DRIFT_LOCK_FD=9
exec python -B run.py "$@"
