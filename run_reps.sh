#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"

SECONDS=0
budget=$((17 * 60))
for rep in 3 4 5; do
    for arm in none md pinned reviewer; do
        # run.py publishes g5 atomically after all preceding checkpoints.
        if [[ -f "results/codex/$arm-$rep/g5.json" ]]; then
            continue
        fi
        remaining=$((budget - SECONDS))
        if (( remaining <= 0 )); then
            echo "Time budget reached. Re-invoke ./run_reps.sh to resume."
            exit 0
        fi
        echo "Running $arm-$rep ($remaining seconds left)"
        if timeout --kill-after=10s "${remaining}s" ./launch.sh codex --arm "$arm" --rep "$rep"; then
            continue
        else
            status=$?
            if (( status == 124 )); then
                echo "Time budget reached. Re-invoke ./run_reps.sh to resume."
                exit 0
            fi
            exit "$status"
        fi
    done
done
echo "All reps 3–5 are complete."
