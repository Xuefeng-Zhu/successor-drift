#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$(realpath "$0")")"
if [[ -n "${SD_ENV_SCRIPT:-}" ]]; then
    source "$SD_ENV_SCRIPT"
fi
export PYTHONDONTWRITEBYTECODE=1
exec python -B run.py "$@"
