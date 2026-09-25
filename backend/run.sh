#!/usr/bin/env bash
# MetroPaws Backend - local run script (macOS/Linux counterpart of run.ps1).
#
# Usage (from anywhere - it switches to the backend directory itself):
#   ./run.sh                      # DEV with auto-reload (the default)
#   ./run.sh --port 8080          # DEV on another port
#   ./run.sh --host 0.0.0.0       # DEV reachable from your phone on the LAN
#   ./run.sh --env prod           # PROD - asks for confirmation, no auto-reload
#   ./run.sh --reload | --no-reload
#
# APP_ENV is set only on the child process, never exported to this shell, so
# pressing Ctrl+C can never leave your terminal pointed at production.

set -euo pipefail

env="dev"
port=8000
# 127.0.0.1 keeps the server off the network; 0.0.0.0 exposes it to the LAN.
bind_host="127.0.0.1"
reload=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --env)       env="$2"; shift 2 ;;
        --port)      port="$2"; shift 2 ;;
        --host)      bind_host="$2"; shift 2 ;;
        --reload)    reload="on"; shift ;;
        --no-reload) reload="off"; shift ;;
        -h|--help)   sed -n '2,12p' "$0"; exit 0 ;;
        *)           echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done

if [[ "$env" != "dev" && "$env" != "prod" ]]; then
    echo "--env must be dev or prod" >&2
    exit 2
fi

cd "$(dirname "$0")"

# Auto-reload defaults on for dev and off for prod: the reloader re-imports the
# app on every file save, and each import runs create_all against the selected
# database.
if [[ -z "$reload" ]]; then
    [[ "$env" == "dev" ]] && reload="on" || reload="off"
fi

red=$'\033[31m'; yellow=$'\033[33m'; cyan=$'\033[36m'; reset=$'\033[0m'

# ── Safety: confirm before pointing a local server at the live database ───────
if [[ "$env" == "prod" ]]; then
    echo
    echo "${red}!! APP_ENV=prod - this server will read and write the LIVE database.${reset}"
    echo "${red}   Starting the app also runs create_all against it (creates missing tables).${reset}"
    if [[ "$reload" == "on" ]]; then
        echo "${red}   --reload will re-run that on every file save.${reset}"
    fi
    read -r -p "   Type PROD to continue: " confirm
    if [[ "$confirm" != "PROD" ]]; then
        echo "${yellow}Aborted.${reset}"
        exit 1
    fi
fi

python=".venv/bin/python"
if [[ ! -x "$python" ]]; then
    echo "${yellow}No .venv found - falling back to the python3 on PATH (create one with: uv sync).${reset}"
    python="python3"
fi

uvicorn_args=(-m uvicorn app.main:app --host "$bind_host" --port "$port")
[[ "$reload" == "on" ]] && uvicorn_args+=(--reload)

echo
echo "${cyan}Environment : $(echo "$env" | tr '[:lower:]' '[:upper:]')${reset}"
echo "${cyan}Listening   : http://$bind_host:$port    (docs at /docs)${reset}"
echo "${cyan}Auto-reload : $reload${reset}"
echo

# The VAR=value prefix scopes APP_ENV to this one process - the parent shell
# never has it, so an interrupted run leaves nothing behind to clean up.
APP_ENV="$env" exec "$python" "${uvicorn_args[@]}"
