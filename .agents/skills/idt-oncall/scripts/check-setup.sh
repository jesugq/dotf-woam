#!/usr/bin/env bash
# Read-only preflight check for IDT on-call setup (CLIs, AWS SSO, Teleport/Lake,
# GitHub CLI, kubectl, and MCP config presence for Cursor and Claude Code).
# Never prints tokens, keys, or secrets.

set -u

OK="OK"
WARN="WARN"
MISS="MISSING"
EXP="EXPIRED"

printf "=== IDT On-Call Preflight Check ===\n\n"

# 1. CLI binaries
printf "1) CLI Tools\n"
for bin in aws tsh gh kubectl npx jq whois; do
  if command -v "$bin" >/dev/null 2>&1; then
    printf "  [%-7s] %-10s (%s)\n" "$OK" "$bin" "$(command -v "$bin")"
  else
    status="$MISS"
    [[ "$bin" == "kubectl" || "$bin" == "whois" ]] && status="$WARN"
    printf "  [%-7s] %-10s (not found in PATH)\n" "$status" "$bin"
  fi
done

# 2. AWS SSO profiles & active sessions
printf "\n2) AWS SSO Profiles (~/.aws/config)\n"
AWS_CFG="${HOME}/.aws/config"
for profile in staging prod-limited; do
  if [[ -f "$AWS_CFG" ]] && grep -qE "^\[profile ${profile}\]" "$AWS_CFG"; then
    if command -v aws >/dev/null 2>&1; then
      if acct=$(aws sts get-caller-identity --profile "$profile" --query Account --output text 2>/dev/null); then
        printf "  [%-7s] %-14s active (account %s)\n" "$OK" "$profile" "$acct"
      else
        printf "  [%-7s] %-14s configured, session expired -> run: aws sso login --profile %s\n" "$EXP" "$profile" "$profile"
      fi
    else
      printf "  [%-7s] %-14s configured, but 'aws' CLI missing\n" "$WARN" "$profile"
    fi
  else
    printf "  [%-7s] %-14s not in ~/.aws/config -> see references/setup-checklist.md\n" "$MISS" "$profile"
  fi
done

# 3. Teleport & Data Lake non-PHI
printf "\n3) Teleport & Non-PHI Data Lake\n"
if command -v tsh >/dev/null 2>&1; then
  tsh_out=$(tsh status 2>&1)
  tsh_rc=$?
  if [[ $tsh_rc -eq 0 ]]; then
    if echo "$tsh_out" | grep -q "access-db-dev-nonphi"; then
      printf "  [%-7s] tsh session    active (role access-db-dev-nonphi present)\n" "$OK"
    else
      printf "  [%-7s] tsh session    active, but role 'access-db-dev-nonphi' not listed\n" "$WARN"
    fi
    if tsh db exec --dbs lake --db-user svc_teleport_devnonphi --db-name simplepractice_pr "SELECT 1;" >/dev/null 2>&1; then
      printf "  [%-7s] lake probe     SELECT 1 succeeded on simplepractice_pr\n" "$OK"
    else
      printf "  [%-7s] lake probe     failed -> check tsh db ls and references/setup-checklist.md\n" "$WARN"
    fi
  else
    printf "  [%-7s] tsh session    not logged in or expired -> run: tsh login --proxy=teleport.simplepractice.com:443\n" "$EXP"
  fi
else
  printf "  [%-7s] tsh            not installed\n" "$MISS"
fi

# 4. GitHub CLI
printf "\n4) GitHub CLI (gh)\n"
if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then
    printf "  [%-7s] gh auth        authenticated\n" "$OK"
  else
    printf "  [%-7s] gh auth        not authenticated -> run: gh auth login\n" "$EXP"
  fi
else
  printf "  [%-7s] gh             not installed\n" "$MISS"
fi

# 5. Staging Kubernetes context (optional)
printf "\n5) Staging Kubernetes (optional, for tr01 checks)\n"
if command -v kubectl >/dev/null 2>&1; then
  if kubectl config get-contexts -o name 2>/dev/null | grep -qx "teleport-staging-main"; then
    printf "  [%-7s] kube context   teleport-staging-main present\n" "$OK"
  else
    printf "  [%-7s] kube context   teleport-staging-main not set -> run: tsh kube login staging-main\n" "$WARN"
  fi
else
  printf "  [%-7s] kubectl        not installed (optional)\n" "$WARN"
fi

# 6. MCP servers configured in Cursor & Claude Code (names only, no secrets)
printf "\n6) MCP Config Presence (names only; OAuth status must be verified in chat)\n"
EXPECTED_MCPS="datadog logzio bugsnag tableau LaunchDarkly linear notion"
OPTIONAL_MCPS="persona"

check_mcp_file() {
  local label="$1"
  local file="$2"
  if [[ ! -f "$file" ]]; then
    printf "  %-13s (%s): file not found\n" "$label" "$file"
    return
  fi
  if ! command -v jq >/dev/null 2>&1; then
    printf "  %-13s (%s): file exists, install 'jq' to inspect server names\n" "$label" "$file"
    return
  fi
  local names
  names=$(jq -r '(.mcpServers // {}) | keys[]' "$file" 2>/dev/null | tr '\n' ' ')
  printf "  %-13s (%s):\n" "$label" "$file"
  for m in $EXPECTED_MCPS; do
    if echo " $names " | grep -iq " $m "; then
      printf "    [%-7s] %s\n" "$OK" "$m"
    else
      if [[ "$m" == "datadog" && "$label" == "Cursor" ]]; then
        printf "    [%-7s] %-12s (not in mcp.json — OK if installed via Cursor Datadog plugin)\n" "$WARN" "$m"
      else
        printf "    [%-7s] %s\n" "$MISS" "$m"
      fi
    fi
  done
  for m in $OPTIONAL_MCPS; do
    if echo " $names " | grep -iq " $m "; then
      printf "    [%-7s] %s (optional)\n" "$OK" "$m"
    else
      printf "    [INFO   ] %s (optional, not configured)\n" "$m"
    fi
  done
}

check_mcp_file "Cursor" "${HOME}/.cursor/mcp.json"
check_mcp_file "Claude Code" "${HOME}/.claude.json"

printf "\nNext: open your AI chat and verify each MCP connector responds (OAuth logins expire periodically).\n"
printf "Full setup instructions: references/setup-checklist.md\n"
