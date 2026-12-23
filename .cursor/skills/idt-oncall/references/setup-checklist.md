# IDT On-Call Setup Checklist

Complete every item below **before your shift starts**. Once configured, run `scripts/check-setup.sh` and verify each MCP connector in a fresh chat.

> **Security rule:** Never paste API keys, personal auth tokens, or session cookies into Slack, Git, or chat messages. Store secrets only in your local `~/.cursor/mcp.json`, `~/.claude.json`, or `~/.zshrc`.

---

## Pre-Shift Checklist

- [ ] **CLIs installed:** `aws`, `tsh` (Teleport), `gh` (GitHub), `jq`, `npx` (Node), optional `kubectl`
- [ ] **AWS SSO configured:** `~/.aws/config` has both `staging` (`458046699939`) and `prod-limited` (`179052657401`)
- [ ] **AWS SSO logged in:** `aws sts get-caller-identity --profile prod-limited` returns `179052657401`
- [ ] **Teleport + Non-PHI Data Lake working:** `tsh status` shows role `access-db-dev-nonphi` and `scripts/lake.sh "SELECT 1;"` succeeds
- [ ] **GitHub CLI authenticated:** `gh auth status` succeeds against `github.com` (`simplepractice` org)
- [ ] **Core MCPs configured & OAuth-authenticated:**
  - [ ] `datadog` (APM metrics & traces, US1 / `sp-prod`)
  - [ ] `logzio` (production nginx & app logs, account `main`)
  - [ ] `bugsnag` (Account & Webapp production exceptions)
  - [ ] `tableau` (2FA & login flow overview dashboards, read-only)
  - [ ] `LaunchDarkly` (production/staging feature flags)
  - [ ] `linear` (`IDT`, `PROD`, Spam Incidents project)
  - [ ] `notion` (Holiday On-Call Plan & runbooks)
  - [ ] `persona` *(optional — only if investigating Persona identity inquiries)*
- [ ] **Datadog On-Call ready:** Slack `/dd page` tested/understood, mobile notifications enabled for Datadog On-Call schedule
- [ ] **Smoke test passed:** Run `scripts/check-setup.sh` + verify MCP probes in chat

---

## 1. CLI Tools (macOS / Homebrew)

```bash
brew install awscli teleport gh jq node
# Optional (for staging tr01 checks):
brew install kubernetes-cli
```

Authenticate GitHub CLI:
```bash
gh auth login
gh repo view simplepractice/sp-sso-account --json nameWithOwner
```

---

## 2. AWS SSO (`staging` + `prod-limited`)

Add both profiles to `~/.aws/config` (they share one SSO session, so one browser login refreshes both):

```ini
[sso-session staging]
sso_start_url = https://practicesimple.awsapps.com/start/#
sso_region = us-west-2
sso_registration_scopes = sso:account:access

[profile staging]
sso_session = staging
sso_account_id = 458046699939
sso_role_name = Developers
region = us-west-2

[profile prod-limited]
sso_session = staging
sso_account_id = 179052657401
sso_role_name = Limited
region = us-west-2
```

Log in and verify both profiles (tokens expire every few hours; refresh at the start of each shift):

```bash
aws sso login --profile prod-limited
aws sts get-caller-identity --profile staging
aws sts get-caller-identity --profile prod-limited
```

**What `prod-limited` gives you (read-only):**
- CloudWatch Logs for **SNS SMS delivery & carrier failures** (`DirectPublishToPhoneNumber/Failure`)
- Client Portal WAF logs (7-day retention)
- EKS control plane, Lambda, and RDS logs
- *(Does NOT grant PHI DB access or ELB access.)*

---

## 3. Teleport & Non-PHI Data Lake

Log in to SimplePractice Teleport:

```bash
tsh login --proxy=teleport.simplepractice.com:443
tsh status
```

Confirm your `Roles:` line includes **`access-db-dev-nonphi`**.
- If you do not have `access-db-dev-nonphi`, request it via the team's standard Teleport/IT access request process before your shift.

Verify Data Lake access with the bundled wrapper:

```bash
~/.cursor/skills/idt-oncall/scripts/lake.sh "SELECT 1;"
```

*(Optional, for checking deployed commits in staging `tr01`):*
```bash
tsh kube login staging-main
kubectl --context teleport-staging-main -n tr01 get deploy sp-sso-account simplepractice
```

**Why `scripts/lake.sh` is needed:**
- Only the `lake` database accepts `svc_teleport_devnonphi` (direct prod DB endpoints reject IAM auth).
- The `_pr` views require `SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci` or MySQL fails with `ERROR 1253`.
- Passing `--db simplepractice_events_pr` allows reading `simplepractice_events_pr.audits` without collation errors.

---

## 4. Bugsnag Personal Auth Token (Required for Bugsnag MCP)

1. Open [Bugsnag](https://app.bugsnag.com) → **My Account** → **Personal Auth Tokens** → **Generate new token**.
2. Name it e.g. `idt-oncall-mcp` and copy it locally.
3. Keep it strictly in your local MCP config (never commit or share).

> **Important:** The Bugsnag MCP command MUST include `--registry=https://registry.npmjs.org` because SimplePractice repositories have an `.npmrc` pointing to Packagecloud, which causes `npx` to fail when launched from inside a repo.

---

## 5. MCP Setup — Option A: Cursor (`~/.cursor/mcp.json`)

Merge the following into `~/.cursor/mcp.json` (replace `<YOUR_BUGSNAG_PERSONAL_AUTH_TOKEN>` with your token):

```json
{
  "mcpServers": {
    "datadog": {
      "url": "https://mcp.datadoghq.com/v1/mcp",
      "headers": {
        "X-Datadog-MCP-Toolsets": "core,visualizations"
      }
    },
    "logzio": {
      "url": "https://api.logz.io/mcp"
    },
    "tableau": {
      "url": "https://mcp.tableau.com"
    },
    "LaunchDarkly": {
      "url": "https://mcp.launchdarkly.com/mcp/launchdarkly"
    },
    "linear": {
      "url": "https://mcp.linear.app/mcp"
    },
    "notion": {
      "url": "https://mcp.notion.com/mcp"
    },
    "bugsnag": {
      "command": "/opt/homebrew/bin/npx",
      "args": [
        "-y",
        "--registry=https://registry.npmjs.org",
        "@smartbear/mcp@latest"
      ],
      "env": {
        "BUGSNAG_AUTH_TOKEN": "<YOUR_BUGSNAG_PERSONAL_AUTH_TOKEN>"
      }
    }
  }
}
```

Then in Cursor:
1. Open **Cursor Settings → Tools & MCP**.
2. Click **Needs login / Authenticate** next to each OAuth server (`datadog`, `logzio`, `tableau`, `LaunchDarkly`, `linear`, `notion`) and complete SSO login in your browser.
   - **Datadog:** select org `sp-prod` (US1). If you also have the Cursor Datadog plugin installed and working, you can keep the plugin and omit `"datadog"` from `mcp.json`; if the plugin errors out, use the HTTP server above.
   - **Logz.io:** sign in with SimplePractice SSO (account `main`).
   - **Tableau:** sign in with SimplePractice SSO (site `simplepractice`).
3. Confirm `bugsnag` shows green with tools listed.

---

## 6. MCP Setup — Option B: Claude Code (User Scope)

Run these commands once from your terminal (they register at user scope in `~/.claude.json`):

```bash
claude mcp add --scope user --transport http datadog https://mcp.datadoghq.com/v1/mcp \
  --header "X-Datadog-MCP-Toolsets: core,visualizations"
claude mcp add --scope user --transport http logzio https://api.logz.io/mcp
claude mcp add --scope user --transport http tableau https://mcp.tableau.com
claude mcp add --scope user --transport http LaunchDarkly https://mcp.launchdarkly.com/mcp/launchdarkly
claude mcp add --scope user --transport http linear https://mcp.linear.app/mcp
claude mcp add --scope user --transport http notion https://mcp.notion.com/mcp

claude mcp add --scope user bugsnag \
  -e BUGSNAG_AUTH_TOKEN="<YOUR_BUGSNAG_PERSONAL_AUTH_TOKEN>" \
  -- /opt/homebrew/bin/npx -y --registry=https://registry.npmjs.org @smartbear/mcp@latest
```

Then open `claude` and run `/mcp` to complete OAuth login for each HTTP server (`datadog`, `logzio`, `tableau`, `LaunchDarkly`, `linear`, `notion`).

---

## 7. Optional MCP: Persona

Only needed if investigating Persona identity-verification inquiries:
1. Export `PERSONA_API_KEY` in `~/.zshrc` (sandbox vs prod depends on the key; without the env var exported, every tool call fails with a misleading 401 even though `/mcp` shows Connected).
2. Add HTTP server `https://mcp.withpersona.com` with headers:
   - `Authorization: Bearer ${PERSONA_API_KEY}`
   - `Persona-Version: 2025-12-08`

> **Note on Semaphore CI:** Semaphore MCP currently returns 401; do not waste time troubleshooting it — paste CI logs manually if needed.

---

## 8. Final Pre-Shift Verification (Run 24h Before Shift)

1. In terminal:
   ```bash
   ~/.cursor/skills/idt-oncall/scripts/check-setup.sh
   ```
   Every required item should show `[OK]`.
2. In a fresh AI chat, ask:
   > "Run `idt-oncall` preflight and verify Datadog, Logz.io, Bugsnag, Tableau, LaunchDarkly, Linear, and Notion respond."
3. Confirm you can see the team's on-call schedule in Datadog On-Call and the Notion Holiday On-Call Plan (`Identity & Trust: Holiday On-Call Plan`).
