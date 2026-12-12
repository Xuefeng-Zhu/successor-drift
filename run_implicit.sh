#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"

# One serial launcher and one wall-clock budget for the complete schedule.
if timeout --kill-after=10s 17m ./launch.sh codex --mode implicit --all; then
    echo "All implicit pressure sessions are complete."
else
    status=$?
    if (( status == 124 )); then
        echo "Time budget reached. Re-invoke ./run_implicit.sh to resume."
        exit 0
    fi
    exit "$status"
fi
