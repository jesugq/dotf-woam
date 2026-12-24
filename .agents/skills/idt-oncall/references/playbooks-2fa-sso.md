# Playbooks: Mandatory 2FA, SNS/SMS, Tableau, Trusted Devices & SSO Alerts

Use these playbooks for Mandatory 2FA daily monitoring, SMS delivery issues, support escalations, SSO 5xx alerts, Bugsnag triage, and distinguishing legitimate third-party automations from attacks.

---

## Playbook 1: Mandatory 2FA Daily Update (Datadog + CloudWatch + Tableau)

### A. SNS SMS Delivery & Peak Rate (Datadog)
- **Dashboard:** `pnx-uin-ixw` (*"2FA setup & sign-in"*, tiles *"2FA Daily Updates"* & *"SMS delivery"*).
- **Mandatory filter check:** Every SNS metric MUST filter **`{phonenumber:phonenumberdirect}`**.
  - **Trap:** Unfiltered `aws.sns.number_of_notifications_*` includes the non-SMS `wiz-cloudtrail` topic, which inflates delivered counts by ~3x and peak/sec by ~5x!
  - SMS rate cap reference: 70/sec.
- **SNS Failed metric trap:** Datadog's SNS Failed tile (`NumberOfNotificationsFailed`) counts **opted-out numbers only**. It does **NOT** include carrier delivery failures!

### B. Real SMS Carrier Failures (AWS CloudWatch)
- Use `--profile prod-limited` (account `179052657401`, region `us-west-2`).
- Query log group `sns/us-west-2/179052657401/DirectPublishToPhoneNumber/Failure` via CloudWatch Logs Insights grouped by `delivery.providerResponse` (see command in [data-sources.md](data-sources.md) §3).
- **Zero-PHI:** Never select or print destination phone numbers.

### C. Overall Sign-In Rate — With 2FA vs Without 2FA (Tableau)
- Datadog cannot measure overall sign-in rate with/without 2FA: `pnx-uin-ixw` only covers `ChallengeResponsesController` (the 2FA step), and `SamlIdpController#create` returns `200` on both success and re-rendered error without a 2FA tag.
- **Authoritative Analytics source:** Tableau Cloud (site `simplepractice`), workbook **`LOGIN EVENT ACTIVITY OVERVIEW`** (`15635216-e225-4604-b872-4deea1a8054d`, daily refresh, data since 2026-08-19):
  - `LOGIN FLOW ACTIVITY OVERVIEW`: view `40a2bfd3-93fc-4cd8-8bbb-8aa20e515612`
  - `ERROR ACTIVITY OVERVIEW`: view `6e5fda00-25cd-4692-acbf-4dfda6be5af3`
  - `2FA OVERVIEW`: view `aa4d9ce3-d066-4316-9efd-a3a43bf3de53`
  - **NEVER open `USER LOGIN ACTIVITY OVERVIEW`** (contains per-user personal data).
- **Query method:** Use `get-view-data` (do not use `query-datasource` — fails without `VizqlDataApiAccess`).
  - Split by 2FA with `viewFilters: {"TWO_STEP_ENABLED": "true"}` and `{"TWO_STEP_ENABLED": "false"}`.
  - **Always verify** the response size/totals differ from unfiltered — Tableau silently ignores unknown filter display names like `"2FA ENABLED"`.
- **Caveats to state when reporting Tableau numbers:**
  - Unit is a "login flow" tied to a known user (non-existent email attempts are generally excluded).
  - Verify with Analytics whether `TWO_STEP_ENABLED` reflects state at login time or current state if flows marked `"false"` show completed 2FA steps.
- **Underlying application event source (if debugging discrepancies):** SSO `log_event` → EHR `POST /accounts/events` → `LogSecurityEventJob` (`simplepractice-events`: `authentication.login.success`, `.success.remember_device`, `.failure`, `.failure.account_locked`). Segment (`Tracking::Segment::Login`) tracks `flow_id`, `2fa_enabled`, `2fa_type` (always count distinct `flow_id`, not raw events).

---

## Playbook 2: Support Question — "I Got a 'New Trusted Device' Email and Didn't Use a New Device"

How the feature actually works (verified in `sp-sso-account`):
- `TRUSTED_DEVICE_ADDED` is sent **every time** a user completes a 2FA code with **"Remember this device"** checked (`MultiFactor::RememberDeviceService`, called from `ChallengeResponsesController#remember_device` under `feature_trusted_devices`).
- It does **not** compare against previously trusted devices — re-remembering the exact same browser after the **30-day TTL** (`DeviceHelper::DEVICE_REMEMBER_TIME`) expires sends the "new trusted device" email again.
- Re-enrolling 2FA does **not** forget existing trusted devices.

**How to investigate a specific EHR user `<ehr_user_id>`:**
1. **Resolve SSO user ID & account UUID (Lake):**
   ```sql
   SELECT e.id AS ehr_user_id, e.account_uuid, s.id AS sso_user_id,
          e.two_step_enabled, e.two_step_method
   FROM simplepractice_pr.users e
   JOIN sso_account_pr.users s ON s.cognito_username = e.account_uuid
   WHERE e.id = <ehr_user_id>;
   ```
2. **Check sent emails (Lake — `sso_account_pr.email_logs`):**
   ```sql
   SELECT id, email_type, created_at
   FROM sso_account_pr.email_logs
   WHERE user_id = <sso_user_id>
     AND email_type = 'TRUSTED_DEVICE_ADDED'
   ORDER BY created_at DESC
   LIMIT 20;
   ```
   *(Use **`sso_user_id`**, NEVER `ehr_user_id`!)*
3. **Check device expiration/cleanup logs (Logz.io):**
   - Search `container.name:sp-sso-account` and `user_id:<sso_user_id>` for `[DeviceStorage]`:
     - `[DeviceStorage] forget_device reason=expired` → prior 30-day remember expired at login (renewal, not compromise).
     - `[DeviceStorage] remove device reason=not_active` → automatic cleanup when opening `/security`.
     - Note: `[DeviceStorage]` logs only record forgets/removals, not which device was remembered.
4. **Find the IP & browser of the event:**
   - Look up `POST /multi_factor/challenge_responses` in Datadog traces by `@account_uuid` (gives browser/OS, sampled), then match its millisecond timestamp against Logz.io `http_path:/multi_factor/challenge_responses` to get `clientip`.
5. **SP Admin "Log In As" note:**
   - "Log In As" only creates a Devise session in EHR; it does **not** create Cognito tokens or add a trusted device to the customer. If an admin opens `/security` while using "Log In As", SSO displays whoever is signed into SSO in the admin's own browser (e.g. a shared CS test account). "Log In As" does appear in the customer's Activity Log > Security with `admin_user_id`.

---

## Playbook 3: SSO 5xx Alerts (Monitor `119236594`) & Known Bugsnag Noise

### Monitor `119236594` — `[WEB] Nginx elevated 5xx rate on account` (>2% in 1 min)
- **First check:** Calculate the **true** 5xx rate using `sum` (not `avg`) and check `sum:trace.rack.request.errors{env:production,service:sp-sso-account}.as_count()`.
- **Known false-positive math:** Nginx metrics come from multiple `logstash-fanout` hosts and the monitor computes `avg:5xx / avg:total_request`. One single `500` on one host divides by per-host average traffic instead of fleet total — so whenever total traffic drops below ~200 req/min (nights UTC & weekends), **a single 500 fires the alert**.
- **Check if the 500s are known noise** before waking anyone up:

### Known Recurring SSO / Bugsnag Noise (Check Before Escalating)
| Signature | Service / Project | Root Cause | Action |
|---|---|---|---|
| `ActionController::UnknownFormat` (406) on `Accounts::ZendeskSessionsController#new` or `ActionView::MissingTemplate` (500, `formats: [:ics]`) on `SamlIdpController#new`, UA `iOS/... dataaccessd/1.0` | `sp-sso-account` / Account (Prod) | Old broken Apple Calendar subscriptions polling Help Center or EHR URLs every hour with `Accept: text/calendar` | Known noise (non-HTML format accepted by `shared/signin` renderers) — not an outage |
| `ActionView::MissingTemplate` (500, `formats: [:json]`) on `SamlIdpController#new` / `AccountsController#index`, UA `Claude-User` or generic bots; or `POST /saml/auth` 302 with empty `email` | `sp-sso-account` / Account (Prod) | Bots/agents requesting JSON or posting without `email` (empty `find_by({})` hits disabled user id 46 → `InvalidEhrUserAccessError` 302; no auth bypass) | Known noise; check `160.79.104.0/21` (Anthropic egress) if `Claude-User` |
| `ActionDispatch::RemoteIp::IpSpoofAttackError` (500 on `/saml/auth`) | `sp-sso-account` / Account (Prod) | Corporate proxies sending `Forwarded` header + `X-Forwarded-For` since `actionpack` 8.1.4.1 | Known bug (users succeed when bypassing proxy; fix is `forwarded_priority = [:x_forwarded]`) |
| `InvalidParameterException: "Credential data is not valid"` (502 in `PasskeysController#complete`) | `sp-sso-account` / Account (Prod) | Concentrated in Safari 17 macOS (~12% failure rate, manual WebAuthn serializer without `credential.toJSON()`) | Known open issue; check if volume suddenly spiked across other browsers |
| `"Access Token has expired"` in `home/security/passkeys#start` | `sp-sso-account` / Account (Prod) | 1-hour Cognito access token not refreshed before `start_web_authn_registration` | Known low-volume issue |
| `NoMethodError: undefined method 'new' for nil` in `multi_factor/verifications#create` (`multi_factorable.rb`) | `sp-sso-account` / Account (Prod) | Missing `session["updated_mfa_option"]` → `CoerceAuthService` returns `nil` | Known issue; watch for spikes after MFA deploys |

---

## Playbook 4: Classifying Cognito 400s in Datadog

- Cognito errors in `sp-sso-account-http` appear as opaque `Net::HTTPBadRequest` 400s (~4–6k/day baseline, mostly wrong passwords).
- **Trace-join recipe (Datadog `execute_code`):**
  1. `listSpans` on `service:sp-sso-account-http @http.status_code:400` to collect `trace_id`s.
  2. In chunks of ≤250 `trace_id`s (with `sleep(1500)` between calls to avoid 429), query root `service:sp-sso-account operation_name:rack.request` grouped by `resource_name` and `@http.status_code`.
  3. For individual traces, call `v2.APMTraceApi.getTraceByID` (returns full unsampled child spans) and walk children from the root span ID.
- **Expected Cognito call sequences on a sign-in ending in `303` (USER_PASSWORD_AUTH):**
  - `200` → plain sign-in, no remembered device
  - `400, 200` → stale device blob (`admin_get_device` returned error/nil, fell back cleanly)
  - `200, 200, 200` → expired device blob cleanup (`admin_get_device`, `admin_forget_device`, `initiate_auth`)
  - Remembered 2FA completion (`ChallengeResponsesController#create`) → 3 Cognito `200`s + `ActionMailer::MailDeliveryJob`.

---

## Playbook 5: Known Third-Party Scrapers & Billing Automations (Not ATO)

Before raising an ATO alarm on high-frequency logins or headless browsers, check if the traffic matches a **known third-party provider invited as a Practice Biller** (practices invite these vendors as team members with their own accounts):

| Pattern | Typical Fingerprint | Typical Behavior | How to Confirm (Lake / Logz.io) |
|---|---|---|---|
| **PracticeVital** (group analytics) | `Chrome 117 Mac` (Evervault egress) + `HeadlessChrome 131` (Oracle egress) | Logs in via headless, polls appointment status report ~570x/day across hundreds of practices | Account email domain `practicevital.com`, `biller` role, high login success rate |
| **AskChart / Klarity** (AI billing agent) | `HeadlessChrome 158` (AWS Ohio/Tokyo) | Reads `treatable-clients`, `overview-items`, `client-files`, claims, diagnostic plans; occasional `PATCH /frontend/insurance-infos` | Email domains `askchart.ai`, `helloklarity.com`, `kiwihealth.com` |
| **Cortexa** (analytics/payroll) | `Chrome 120 Mac` (AWS Virginia) | Triggers `PayPeriodsController#generate_report` | Email domain `usecortexa.com` |
| **External billing companies** | Cloud/hosting IPs (GCP, Micron Hosting, India/Philippines ISPs) | High weekday volume, **~95–99% login success**, completes 2FA programmatically on some accounts, submits insurance claims/payments | Consistent weekday schedule in Logz.io, `biller` role, dedicated vendor domains |
| **Calendar `.ics` fetchers** | `dataaccessd` (Apple) or `python-requests` (AWS Ohio) | Millions of `GET /ical/<token>` requests/day | Only touches `/ical/`, no SSO login |

**Rule of thumb:** High login success rate (~95%+) + weekday-only schedule + `biller` role + vendor email domain = third-party automation (Product/Security tracking, **not** an active ATO emergency). Low login success rate + rotating IPs or brand-new single-day IP + `clinician_admin` accounts + client/invite bursts or exports = **treat as ATO and escalate**.
