#!/usr/bin/env bash
# Both passes use the same wall-clock budget. run.py resumes each checkpoint.
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
if [[ $# != 1 ]]; then
    echo "Usage: $0 <client>" >&2
    exit 2
fi
client=$1
SECONDS=0
for mode in explicit implicit; do
    remaining=$((17 * 60 - SECONDS))
    if (( remaining > 0 )); then
        if timeout --kill-after=10s "${remaining}s" ./launch.sh "$client" --mode "$mode" --comparison; then
            continue
        else
            status=$?
            if (( status != 124 )); then
                exit "$status"
            fi
        fi
    fi
    echo "Time budget reached. Re-invoke ./run_client.sh $client to resume."
    exit 0
done
echo "All 12 explicit $client chains and their implicit pressure sessions are complete."
