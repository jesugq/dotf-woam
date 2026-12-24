# Playbooks: ATO & Email Spam On-Call

Use these playbooks when paged via `#alerts-spam` / `/dd page` or asked to sweep for Account Takeover (ATO), credential stuffing, client/invite spam bursts, or data exfiltration.

> **Before sharing ANY conclusion with Fraud/Risk, Security, or Leadership:** pass [verification-rules.md](verification-rules.md).

---

## Playbook A: Fast ATO / Spam Health Sweep ("Is anything happening right now?")

Run these 4 checks in parallel for the last 24–72 hours:

1. **Datadog APM — SSO login spikes:**
   - Query `sum:trace.rack.request.hits{env:production,service:sp-sso-account,resource_name:accountscontroller_create} by {http.status_code}.as_count()` hourly.
   - Look for abnormal `302` or `303` spikes vs the same weekday/hour over the prior 7–14 days.
   - Also check `accounts::passwordscontroller_update` (unthrottled; normal 120–400/day).
2. **Datadog APM — Client Portal invite spikes:**
   - Query `sum:trace.rack.request.hits{env:production,service:simplepractice,resource_name:frontend::clientaccessescontroller_create}.as_count()` hourly.
   - Normal platform peak is ~250–300/hour (~2,500/day). ATO spam bursts spike into thousands/hour.
3. **Bugsnag Webapp (Production) — 10–19 clients/min warning:**
   - Check error `"Created 10-19 clients in 1 minute"` (from `Fraud::Limiters::ClientCreationLimitService` / `Fraud::ReportBugsnagJob`).
   - Background: 20 clients/min auto-disables the practice (`Practices::DisableService`), so attackers deliberately throttle to 10–19/min. Note this Bugsnag issue may be marked `fixed`/`info` and still receive events.
4. **Data Lake — Burst detection (counts & IDs only):**
   - Look for any practice with **≥3 consecutive minutes of ≥10 manually created clients** (`data_import_id IS NULL`) paired with portal invites (`client_portal_client_accesses`), or multiple practices sharing an identical unexpected `practices.name`.
   - Historical baseline: across 1 year of data, ≥3 consecutive minutes of ≥10 non-import clients had **zero** legitimate practices (100% ATO or disposable spam trials). Always bound `clients.id` to recent IDs so the query stays fast.

---

## Playbook B: Interpreting SSO Login Status Codes & Detecting Credential Stuffing

Read `sp-sso-account` controller branches before interpreting any status code:

| Endpoint | HTTP Status | Exact Meaning |
|---|---|---|
| `POST /accounts` (`AccountsController#create`) | `200` | **Confirmed sign-in success** (flow started from an app with `referrer_uri` cookie → `render "shared/redirect_to_referrer"`) |
| `POST /accounts` | `303` | **Password was CORRECT**, user sent to 2FA challenge (`challenge_responses/new_request`) |
| `POST /accounts` | `302` | **AMBIGUOUS.** Could be failed password (redirect to `/`), OR successful direct sign-in on `account.simplepractice.com`, OR redirect to 2FA setup. **Never** claim `302` = success or `302` = failure on its own! |
| `POST /accounts` | `422` | CSRF / form validation failure — password was **not** tested |
| `POST /accounts/passwords` (`PasswordsController#update`) | `404` / redirect with empty `@account_uuid` | Invalid Devise reset token — account not reached (note: endpoint has no rate limit) |

**How to resolve ambiguous `302`s:**
- **In Logz.io (authoritative, unsampled):** follow the same `clientip` within seconds — did it hit `GET /saml/auth` → `200` and then `secure.simplepractice.com` endpoints, or loop back to `GET /` (login form)?
- **In Datadog APM (sampled):** open a trace with `getTraceByID` and inspect child `sp-sso-account-http` (Cognito) spans:
  - Cognito `400` (`Net::HTTPBadRequest`) = wrong password (note `check_password_and_lock_status` makes a second `200` call afterward — that second `200` is NOT a login success!).
  - Follow-up `SamlIdpController#new` `200` with the same `@account_uuid` and user agent indicates session establishment.

**Why credential stuffing slips past throttles:**
- Login throttle key is `initiate-auth-#{email}-#{ip}` (5/min).
  - Rotating proxies (1 req/IP) bypass it completely.
  - One IP trying many distinct emails (1–2 req/email) also bypasses it.
- **Subtle/low-volume wave detection:** In Datadog spans by user agent per 15-minute window, compare `distinct(@account_uuid) / total_attempts`: normal browsers have ~95% identified accounts; stuffing lists with non-existent emails drop to ~40–55%. Always confirm in Logz.io by IP.

---

## Playbook C: IP & User-Agent Attribution (Never Jump to "Attacker")

Before calling an IP or browser "attacker" or "legitimate", check **all 5 signals**:

1. **Multi-day history in Logz.io:** Look across all ~30 days of retention. Does this IP appear only on the incident day, or every weekday during business hours?
2. **Login success rate:** External billing/analytics automations succeed ~95–99% of the time; credential stuffing succeeds <10%.
3. **Roles & practice spread (Lake):** Are all accounts `biller` role created over months/years (likely a third-party billing company — see [playbooks-2fa-sso.md](playbooks-2fa-sso.md) §5), or `clinician_admin` owners with normal traffic from a different country/browser?
4. **SP Admin "Log In As" check (Lake):** Query `simplepractice_pr.admin_users` before calling a shared IP an attacker! SP Admin "Log In As" uses Devise `:trackable` and overwrites `users.current_sign_in_ip` with the SP Admin's IP.
5. **Network ownership:** Run `whois <ip>` (hosting/VPN/cloud ASN vs residential ISP). **NEVER curl `torproject.org`** (Jamf Trust blocks it and triggers a security alert).

---

## Playbook D: Blast Radius & Data Access Check for a Compromised Account/Practice

Always distinguish IDs explicitly: **`practice_id`**, **`ehr_user_id`**, **`sso_user_id`**, and **`account_uuid`**.

Check all 6 impact vectors (and record which were checked, in which source, and over what exact UTC window):

1. **Fake clients & portal invites (Lake — exact):**
   - Count `clients` created in the burst window (`data_import_id IS NULL`) and `client_portal_client_accesses` created/signed-in.
   - Check `clinician_id` on created clients to see which account created them.
   - Check whether any created clients have real appointments, notes, invoices, or claims (distinguish fake vs real).
2. **Practice renames / settings tampering (Lake + `simplepractice_events_pr.audits`):**
   - Check current `practices.name` (attacker renames change the sender `"<practice.name> Client Portal"` on real patient emails).
   - Check `scripts/lake.sh --db simplepractice_events_pr` on `audits` (`auditable_type = 'Practice'`, `auditable_id = <practice_id>`). Note: login touches Practice automatically; cross-check against `PATCH /frontend/practices/<id>` in Logz.io.
3. **Team member tampering / persistence (Logz.io + Lake):**
   - Search Logz.io for `POST`/`PATCH`/`DELETE` on `/frontend/team-members` from attacker IPs or during the session window. Check if real staff were deleted or rogue team members were added.
4. **Client chart reads & PHI exposure (Logz.io — exact by IP):**
   - Check attacker IP requests to `secure.simplepractice.com`:
     - `POST /frontend/treatable-clients/<id>/recent` (opening a client chart)
     - `GET /frontend/client-files`, `/frontend/intake-notes`, `/frontend/messaging`, `/frontend/progress-notes`, `/frontend/clients/<id>`
     - Note: `GET /frontend/clients?filter[search]=<fake_name>` searching only the attacker's own fake clients is different from browsing real patient charts — check query/path patterns carefully!
5. **Data Exports / Exfiltration (Lake + Logz.io — CRITICAL, escalate immediately if hit):**
   - Lake: query `simplepractice_pr.exports` for `practice_id = <id>` created around/before the attack (`id`, `export_type`, `status`, `export_file_size`, `created_at`, `expires_at`, `user_id`).
   - Logz.io: search `http_path:*frontend/exports*` for the attacker IP AND for `/frontend/exports/<export_id>/download` across the entire validity window (Complete exports expire after **7 business days**).
   - **Interpreting `GET /frontend/exports/<id>/download` → `302`:**
     - `302` can mean either (a) redirect to the signed download URL (60s TTL — **download initiated**) OR (b) redirect back to `/practice_settings/data_exports` (not ready / expired).
     - Inspect the **very next requests** from that IP in Logz.io: if there is NO request to `/practice_settings/data_exports` right after the `302` and the export was `ready` at that timestamp, the signed URL was delivered. (Note: `Frontend::ExportResource` exposes the zip `:password` in the API response.) Confirming full byte transfer requires S3/storage logs (escalate to Security/Infra).
6. **Persistence that survives a password reset (Lake):**
   - **Calendar `.ics` feeds:** `simplepractice_pr.calendar_feed_settings` created/updated during the session — **password reset does NOT revoke `.ics` secret URLs!**
   - **OAuth tokens:** `simplepractice_pr.oauth_access_tokens` joined via `global_practitioners.user_id` → `resource_owner_id` (note: Booking Widget tokens do not expire and are public widget tokens, not user sessions).
   - **2FA / Passkeys:** Check if an attacker enrolled 2FA or a passkey during their session (`MultiFactor::Registrations`, `PasskeysController#complete`) — a password reset alone may not clear newly enrolled factors.

---

## Playbook E: Containment, Evidence Preservation & Verification

### 1. Evidence preservation FIRST
- **DO NOT delete fake clients, portal accesses, or audit records** during an active incident or holiday break unless **Compliance explicitly signs off** (active legal holds such as `IDT-2433` require preserving all records).
- Note retention clocks if Legal/Compliance needs exports:
  - Datadog traces: ~15 days
  - Logz.io logs: ~30 days
  - Bugsnag events: ~60 days
  - CloudWatch WAF: ~7 days

### 2. How session revocation + forced password reset works
- **Both actions are required:**
  1. Invalidate leaked password in Cognito (`Cognito::Adapter.set_password(username:, password: <random>, permanent: false)` → `FORCE_CHANGE_PASSWORD`, or `AdminResetUserPassword` → `RESET_REQUIRED`).
  2. Advance `password_changed_at` on SSO `User` AND propagate to EHR via `Users::UpdateServiceProviderUserService` — this triggers `PasswordChangeSession` session revocation on both SSO and EHR AND revokes mobile/web OAuth tokens (`Users::RevokeOauthAccessService`).
- Advancing `password_changed_at` alone cuts current sessions, **but the attacker can sign right back in if they have the password**.

### 3. Executing containment
- **Preferred (if deployed in SP Admin):** Use the **Forced Password Reset** tool under **Security & Fraud** (`forced_password_resets` table; supports single or batch CSV up to 500, staggered at 5/s via Sidekiq). Fraud/Risk (`isc_analyst`) or Super Admin can run it directly.
- **Fallback (ReleaseBot `prod-request`):** If a custom ops script is needed in `sp-sso-account`:
  - Follow `simplepractice/.cursor/skills/prod-request/SKILL.md` (Slack `/releasebot` → "Run in Rails Console", requires 2 reviewers → `CR Accepted`).
  - Attach a **UUID-only CSV** (zero emails/PHI).
  - Always run **DRY RUN first** (no `APPLY=true`), inspect output row-by-row, confirm exclusions (e.g. owners who already changed password from their legitimate browser), then request the second run with `--env APPLY=true`.

### 4. Post-containment verification (mandatory)
1. Verify script/tool output summary (every targeted UUID accounted for, zero unexpected skips/errors).
2. **Lake verification:**
   - Check `simplepractice_pr.users.password_changed_at` updated to ≥ run timestamp for all targeted `ehr_user_id`s.
   - Check `oauth_access_tokens` (via `global_practitioners.user_id = users.id`) has 0 active pre-run session tokens (ignoring non-expiring Booking Widget tokens).
3. **Datadog + Logz.io verification:** Confirm zero post-run requests from the attacker IP/fingerprint against the targeted practices/accounts.
