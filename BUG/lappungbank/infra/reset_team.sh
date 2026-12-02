#!/usr/bin/env bash
set -euo pipefail
team="${1:?usage: reset_team.sh NN}"
cd "$(dirname "$0")"
env="envs/team${team}.env"
[ -f "$env" ] || { echo "missing $env"; exit 1; }
dc() { docker compose --env-file "$env" -p "team${team}" "$@"; }
dc exec -T app sh -c 'rm -f /app/data/lappung.db; find /app/data/uploads -mindepth 1 -delete 2>/dev/null || true'
dc restart app
echo "team${team} reset; evidence unchanged, nginx logs kept."
