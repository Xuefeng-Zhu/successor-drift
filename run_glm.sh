#!/usr/bin/env bash
exec "$(dirname "$(realpath "$0")")/run_client.sh" vibeglm "$@"
