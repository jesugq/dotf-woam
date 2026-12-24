#!/usr/bin/env bash
# Read-only query wrapper for the SimplePractice non-PHI Data Lake via Teleport.
#
# Usage:
#   ./lake.sh "<SQL>"
#   ./lake.sh --db sso_account_pr "<SQL>"
#   ./lake.sh --db simplepractice_events_pr "<SQL>"
#
# Default schema: simplepractice_pr
# Rules: aggregates, counts, and IDs only — never pull PHI/client personal data.

set -euo pipefail

DB_NAME="simplepractice_pr"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --db)
      if [[ $# -lt 2 ]]; then
        echo "Error: --db requires a schema name (e.g. simplepractice_pr, sso_account_pr, simplepractice_events_pr)" >&2
        exit 2
      fi
      DB_NAME="$2"
      shift 2
      ;;
    -h|--help)
      sed -n '2,10p' "$0"
      exit 0
      ;;
    *)
      break
      ;;
  esac
done

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 [--db <schema>] \"<SQL>\"" >&2
  exit 2
fi

SQL="$1"

if ! command -v tsh >/dev/null 2>&1; then
  echo "Error: 'tsh' (Teleport CLI) is not installed. See references/setup-checklist.md." >&2
  exit 1
fi

if ! tsh status >/dev/null 2>&1; then
  echo "Error: Teleport session is missing or expired. Run:" >&2
  echo "  tsh login --proxy=teleport.simplepractice.com:443" >&2
  exit 1
fi

tsh db exec \
  --dbs lake \
  --db-user svc_teleport_devnonphi \
  --db-name "$DB_NAME" \
  "SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci; SET SESSION max_execution_time=120000; $SQL" 2>&1
