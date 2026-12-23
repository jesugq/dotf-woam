---
name: idt-oncall
description: >-
  Identity & Trust (IDT) on-call setup, preflight verification, and fast
  production investigation for SimplePractice (sp-sso-account and EHR). Covers
  configuring MCPs (Datadog, Logz.io, Bugsnag, Tableau, LaunchDarkly, Linear,
  Notion, Persona), AWS SSO (staging and prod-limited CloudWatch), Teleport
  non-PHI Data Lake, and gh CLI; then runs quick-ask triage for Account Takeover
  (ATO) / email spam bursts, Mandatory 2FA / SNS SMS delivery / Tableau sign-in
  rates, trusted-device support questions, and SSO/Cognito/Bugsnag alerts. Use
  when setting up IDT on-call access, running a pre-shift check, investigating
  ATO, credential stuffing, client/invite spam bursts, 2FA/SNS metrics,
  trusted-device emails, SSO 5xx alerts, or Bugsnag errors.
---

# IDT On-Call: Setup & Fast Investigation

This skill has two jobs:
1. **Before the shift:** help an engineer configure and verify every MCP, AWS profile, Teleport/Lake connection, and CLI tool so they never stall during an incident.
2. **During the shift:** turn a quick chat question into a fast, cross-sourced, verified answer without exposing PHI or sending unconfirmed claims to Fraud/Risk/Security.

**Reference docs (read on demand):**
- Setup & copy-paste configs: [references/setup-checklist.md](references/setup-checklist.md)
- Source recipes, retention & traps: [references/data-sources.md](references/data-sources.md)
- ATO / Email Spam playbooks: [references/playbooks-ato.md](references/playbooks-ato.md)
- Mandatory 2FA, SNS, Tableau, Trusted Devices & SSO errors: [references/playbooks-2fa-sso.md](references/playbooks-2fa-sso.md)
- Verification & Zero-PHI rules + report template: [references/verification-rules.md](references/verification-rules.md)

---

## Mode 1: Setup or Pre-Shift Preflight

Run this whenever an engineer asks to set up on-call, says "check my setup", or starts a new on-call investigation session.

1. Run the local CLI/config check:
   ```bash
   bash scripts/check-setup.sh
   ```
2. In parallel, probe the live MCP connectors available in this chat:
   - **Datadog**: load `datadog/traces` + `datadog/code-exec` (if available) and run a 24h scalar check on `sum:trace.rack.request.hits{env:production,service:sp-sso-account}.as_count()`.
   - **Logz.io**: verify `search_logs` responds (e.g., 1-hour count on `container.name:sp-sso-account`).
   - **Bugsnag**: verify `bugsnag_list_projects` or project `6318cfcc6f9c3c0011a0928c` ("Account (Production)").
   - **Tableau**: verify read-only access (only needed for 2FA/sign-in rate dashboards).
   - **LaunchDarkly / Linear / Notion**: check connection status when relevant to the task.
3. Report status in one concise table (**Source | Status | What you lose if missing | Exact fix command**).
4. If the user is in **setup mode**, walk them through every missing or unauthenticated item using [references/setup-checklist.md](references/setup-checklist.md). Never ask them to paste tokens into chat.
5. If the user is in **investigation mode**, continue immediately with the working sources and state explicitly what could not be checked because of any missing source.

---

## Mode 2: Fast Investigation — Where to Look First

Pick the right source immediately. Never guess or search a source that does not hold the data.

| Question | Primary source(s) | Key trap to avoid |
|---|---|---|
| Real traffic volume, error rate, hourly spikes, 5xx alerts | **Datadog APM metrics** (`env:production`, `apm_resource_stats` or `trace.rack.request.hits`) | Retained spans are a sample (~50% SSO, ~20% slow EHR) — never use spans for totals or to prove absence |
| Real client IP, exact request sequence, full unsampled request counts, nginx access logs, SSO app logs | **Logz.io MCP** (`search_logs`) | Fixed 2-day window ending `now - day_offset` days (~30d retention). **Never** use Logz.io AI agents (`OrionIQ` / `invoke_ai_agent`) |
| Exact DB state: 2FA status, roles, client-creation bursts, exports, `password_changed_at`, `email_logs`, `calendar_feed_settings` | **Data Lake non-PHI** (`scripts/lake.sh`) | Live `_pr` views only. Today's DB state is NOT incident-day state. Use `COLLATE utf8mb4_general_ci` when joining EHR↔SSO emails |
| Cognito 400s, trace call sequences, user-agent / `@account_uuid` / `@practice_id` | **Datadog APM traces** (`execute_code` + `getTraceByID`) | Spans strip query strings and have no client IP. Space `execute_code` API calls (~1.5s) to avoid 429 |
| SNS SMS carrier failures, WAF (Client Portal only), EKS/RDS logs | **AWS CloudWatch** (`--profile prod-limited`, account `179052657401`) | Datadog SNS Failed tile counts **opted-out only**; carrier failures live only in CloudWatch `DirectPublishToPhoneNumber/Failure` |
| Mandatory 2FA SNS delivered / peak rate | **Datadog Dashboard `pnx-uin-ixw`** | Must filter `{phonenumber:phonenumberdirect}` — unfiltered SNS metrics include `wiz-cloudtrail` non-SMS noise |
| Sign-in rate with vs without 2FA | **Tableau MCP** (`LOGIN EVENT ACTIVITY OVERVIEW`, `2FA OVERVIEW`) | Use `get-view-data` with exact filter key `TWO_STEP_ENABLED` (display name `"2FA ENABLED"` is silently ignored). Never open `USER LOGIN ACTIVITY OVERVIEW` (PII) |
| App exceptions, user counts, `Created 10-19 clients in 1 minute` alerts | **Bugsnag MCP** | Account (Prod) = `6318cfcc6f9c3c0011a0928c`; also check Webapp (Prod). Events retain ~60d |
| Feature flag state or rollout timing | **LaunchDarkly MCP** (project `default`, env `production`/`staging`) | Gradual metric steps with no commit are often flag rollouts |
| Recent deploys, code branches, controller logic, commit dates | **`gh` CLI** + local repos (`~/dev/sp-sso-account`, `~/dev/simplepractice`) | Local clones may be shallow — use `gh api repos/simplepractice/<repo>/commits` for history |
| Existing tickets, preservation holds, on-call plan & runbooks | **Linear MCP** (`IDT`, `PROD`, Spam Incidents project) & **Notion MCP** | Check Linear before filing anything; never create/edit tickets without explicit approval |

---

## Quick-Ask Routing

Match the engineer's question to the right playbook and read that reference file before querying:

- **ATO / Email Spam / Credential Stuffing / Suspicious IP / Client Burst / Export Exfiltration / Practice Rename:**
  Read [references/playbooks-ato.md](references/playbooks-ato.md).
- **Mandatory 2FA Daily Update / SNS SMS / CloudWatch Failures / Tableau Sign-in Rate / Trusted Device Email / Cognito 400s / Bugsnag or Monitor `119236594` Alert / Scraper vs Attacker:**
  Read [references/playbooks-2fa-sso.md](references/playbooks-2fa-sso.md).
- **Exact query templates, Logz.io DSL, Lake schemas, CloudWatch commands, Datadog SDK snippets:**
  Read [references/data-sources.md](references/data-sources.md).
- **Before writing ANY summary for Fraud/Risk, Security, Compliance, CS, or Linear:**
  Read and pass [references/verification-rules.md](references/verification-rules.md).

---

## On-Call Response Protocol (ATO / Email Spam)

From the team plan (*Identity & Trust: Holiday On-Call Plan* in Notion):
- **Fraud/Risk stays first responder** (triage `#alerts-spam`, disable via Security Request, customer comms). Engineering is paged via `/dd page` (target: **Identity & Trust**) when containment needs investigation, a script, or a config/code change.
- **When paged:**
  1. Acknowledge in thread: *"Ack, I'm on it. Next update at HH:MM."*
  2. Confirm scope with Fraud/Risk: which practices, what pattern, what Security Requests are already filed.
  3. Investigate & contain (Forced Password Reset tool in SP Admin if deployed, or ReleaseBot `prod-request` script in `sp-sso-account` — see [references/playbooks-ato.md](references/playbooks-ato.md)).
  4. **Preserve evidence — DO NOT delete data.** Legal/Compliance hold rules apply (e.g., IDT-2433). Never delete fake clients or portal accesses without Compliance sign-off.
  5. **Escalate immediately** to Engineering Leadership → Security if impact expands, data access / export exfiltration is suspected, or payments are touched.
  6. **Hand off:** 3-line summary (what happened, what was done, what is open) in the Linear issue before ending shift.

---

## Hard Guardrails (Never Violate)

1. **Zero PHI:** In Logz.io, Datadog, CloudWatch, Lake, and Tableau, query **aggregates, counts, and IDs only**. Never fetch client names, emails, clinical notes, Stripe `json_body.error`, SendGrid `email`, DrFirst `body`, postfix recipients, or Tableau's `USER LOGIN ACTIVITY OVERVIEW`.
2. **Read-only outside this laptop:** Never post comments/tickets in Linear, PRs/comments in GitHub, edits in Datadog (even if write access exists), or Slack messages unless the engineer explicitly asks and approves the exact draft.
3. **Never curl `torproject.org`:** Jamf Trust blocks it and fires a security threat alert on corporate laptops. Use `whois <ip>` to check for Tor exit netnames, or ask Security.
4. **Never use Logz.io AI agents (`OrionIQ` / `invoke_ai_agent`):** Query raw `search_logs` directly and perform the analysis yourself.
5. **Confirm before reporting:** Never state an inference as fact, never confuse `user_id` / `practice_id` / `account_uuid`, never interpret an HTTP `302` without checking controller branches, and always label claims **Proven / Probable / Unproven** with their source.
