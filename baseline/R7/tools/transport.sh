#!/usr/bin/env bash
set -euo pipefail
project=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export PYTHONPATH="$project/src${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
mode=${1:-}
case "$mode" in
 bootstrap|put|run-stdin|submit)
   printf '%s\n' 'Legacy mutation entry disabled. Use the v3 owner-bound bootstrap/deployment/native controller.' >&2
   exit 2 ;;
 status|fetch)
   shift
   test "$#" = 3 || { printf '%s\n' 'Usage: transport.sh status|fetch CONTEXT.json OPERATION_ID NEW_CONTROLLER_DIR' >&2; exit 2; }
   exec python3 -B "$project/tools/transport_readonly.py" "$mode" "$@" ;;
 *) printf '%s\n' 'Use a frozen read-only helper or v3 owner-bound controller; arbitrary stdin and legacy mutations are disabled.' >&2; exit 2 ;;
esac
