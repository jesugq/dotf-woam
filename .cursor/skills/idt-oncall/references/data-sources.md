# Data Sources: Recipes, Retention & Traps

Use this reference for exact query shapes, retention limits, and known pitfalls across every SimplePractice observability and data source.

---

## 1. Datadog APM (`sp-prod`, `env:production`)

- **What lives here:** APM metrics (100% exact counts, ~15-month retention) and retained APM traces/spans (~15-day retention).
- **What does NOT live here:** Application logs (they are in Logz.io). Datadog Logs only holds security feeds (CloudTrail, GSuite, Okta, GitHub, Wiz). Spans have **no client IP** and **strip query strings**.
- **Environment tag:** Always use `env:production` (not `prod`).
- **Key services:**
  - SSO: `sp-sso-account`, `sp-sso-account-http` (outbound Cognito calls to `cognito-idp.us-west-2`), `sp-sso-account-mysql`, `sp-sso-account-redis`, `sp-sso-account-sidekiq`
  - EHR: `simplepractice`, `simplepractice-mysql`, `simplepractice-redis`, `simplepractice-sidekiq`
- **Tool preference:** Load `datadog/traces` and `datadog/code-exec` first, then use `execute_code` with `search_datadog_sdk` to combine queries in one script.
- **Key traps:**
  - **Sampling:** SSO retains ~50% of spans; EHR uses diversity sampling (~20% of slow requests). **Never** use retained spans for totals, error rates, or to claim an event "did not happen". Use APM metrics for totals.
  - **Resource stats:** Use `dataSource: "apm_resource_stats"` (`total_time`, `hits`, `latency_p50`, `latency_p95`, `error_rate`). Never sum `trace.rack.request.duration` via scalar query (orders of magnitude off).
  - **Resource name format:** In metric queries, lowercase with `#` replaced by `_` (e.g. `resource_name:accountscontroller_create`, `resource_name:frontend::clientaccessescontroller_create`). In span queries, escape `::` (`Frontend\:\:ClientsController#create`).
  - **Rate limits (429):** When looping `listSpans` / `aggregateSpans` in `execute_code`, run serially in chunks of ≤250 IDs with `pageLimit: 500` and `await sleep(1500)` between calls.
  - **Useful span facets:** `@account_uuid`, `@user_id` (SSO ID on `sp-sso-account`, EHR ID on `simplepractice`), `@practice_id`, `@http.status_code`, `@http.useragent`, `@error.type`, `trace_id`.

**Useful metric queries:**
```
# Hourly SSO login volume by status code (302 spike check)
sum:trace.rack.request.hits{env:production,service:sp-sso-account,resource_name:accountscontroller_create} by {http.status_code}.as_count()

# Hourly client portal invite creations (normal peak ~300/h; ATO bursts >1,500/h)
sum:trace.rack.request.hits{env:production,service:simplepractice,resource_name:frontend::clientaccessescontroller_create}.as_count()

# Password reset updates (normal 120-400/day; unthrottled endpoint)
sum:trace.rack.request.hits{env:production,service:sp-sso-account,resource_name:accounts::passwordscontroller_update}.as_count()

# Exact SSO 5xx count (compare against nginx monitor 119236594)
sum:trace.rack.request.errors{env:production,service:sp-sso-account}.as_count()
```

---

## 2. Logz.io MCP (`search_logs`, account `main`)

- **What lives here:** Full unsampled nginx access logs (with real client IP, host, path, HTTP verb, status, user agent, duration) and Rails application logs (`SimpleLogger`) for `sp-sso-account` and `simplepractice`.
- **Retention:** ~30 days.
- **Hard rule:** **Never use Logz.io AI agents (`OrionIQ` / `invoke_ai_agent`).** Always query raw `search_logs` directly and analyze full data yourself.
- **Window math (critical trap):**
  - `search_logs` searches a fixed **2-day window** ending at `now - day_offset days`.
  - Example: on Dec 16 at 18:00 UTC, `day_offset: 6` covers Dec 8 18:00 UTC → Dec 10 18:00 UTC.
  - Always pick the `day_offset` that covers your target timestamp AND add an explicit `range` filter on `@timestamp`.
- **Key fields (`vector` log type):**
  - `clientip` — exact `term` match works
  - `http_host` — e.g. `account.simplepractice.com`, `secure.simplepractice.com`
  - `http_path` — `keyword` type; for substring match use `http_path:*<id>*` + `http_verb` filter and verify exact path segments
  - `http_verb` — `GET`, `POST`, `PATCH`, `PUT`, `DELETE`
  - `http_status_code` — `200`, `302`, `303`, `422`, `500`, etc.
  - `container.name` — `sp-sso-account`, `sp-sso-account-sidekiq`, `simplepractice`, etc.
  - `user_id` — present in Rails app logs (`SimpleLogger`), **SSO user ID** in `sp-sso-account`
  - `time_duration` — actual request duration
  - `logzio-signature` — use instead of `message` (which cannot be aggregated) + `top_hits`
- **Aggregation quirks:**
  - Two-level nested buckets are blocked; run separate filtered aggregations.
  - Leading wildcards (`*foo*`) only work inside aggregation filters, not always in top-level queries.
  - Aggregation counts in OpenSearch/Logz.io are **approximate** (`doc_count_error_upper_bound`) — state "approximate" in reports.
- **Zero-PHI rule:** Use aggregations/counts. If inspecting individual lines, restrict `_source` to non-PII fields (`@timestamp`, `clientip`, `http_host`, `http_verb`, `http_path`, `http_status_code`, `user_agent`, `container.name`, `user_id`, `time_duration`). **Never** pull Stripe `json_body.error`, SendGrid `email`, DrFirst `body`, or postfix recipient lines.

---

## 3. AWS CloudWatch (`--profile prod-limited`, account `179052657401`, `us-west-2`)

- **What lives here:**
  - SNS SMS delivery logs (`sns/us-west-2/179052657401/DirectPublishToPhoneNumber`) and **carrier failure logs** (`sns/us-west-2/179052657401/DirectPublishToPhoneNumber/Failure`)
  - Client Portal WAF logs (`clientsecure.me` / `appt.to`, 7-day retention)
  - EKS control plane, Lambda, RDS logs
- **What does NOT live here:** Rails app logs, nginx access logs, ELB logs (denied to `Limited` role).
- **Zero-PHI rule:** Never print phone numbers (`destination`) from SNS logs — aggregate by `providerResponse` / `status` only!

**Example: count SNS SMS carrier failure reasons (no phone numbers printed):**
```bash
# Find exact SNS failure log group name
aws logs describe-log-groups --profile prod-limited --region us-west-2 \
  --log-group-name-prefix "sns/us-west-2/179052657401/DirectPublishToPhoneNumber" \
  --query 'logGroups[].logGroupName' --output text

# Run CloudWatch Logs Insights query grouped by providerResponse (last 24h)
START=$(date -v-24H +%s)
END=$(date +%s)
QID=$(aws logs start-query --profile prod-limited --region us-west-2 \
  --log-group-name "sns/us-west-2/179052657401/DirectPublishToPhoneNumber/Failure" \
  --start-time "$START" --end-time "$END" \
  --query-string 'stats count() as failures by delivery.providerResponse | sort failures desc | limit 25' \
  --query queryId --output text)
sleep 3
aws logs get-query-results --profile prod-limited --region us-west-2 --query-id "$QID"
```

---

## 4. Non-PHI Data Lake via Teleport (`scripts/lake.sh`)

- **Access:** Teleport DB `lake`, user `svc_teleport_devnonphi` (role `access-db-dev-nonphi`). No other prod DB accepts this user.
- **Schemas (real-time live `_pr` views):**
  - `simplepractice_pr` (default in `scripts/lake.sh`) — EHR tables (`users`, `practices`, `clients`, `client_portal_client_accesses`, `exports`, `oauth_access_tokens`, `global_practitioners`, `calendar_feed_settings`, `admin_users`, `email_events`)
  - `sso_account_pr` — SSO tables (`users`, `email_logs`, etc.)
  - `simplepractice_events_pr` — `audits`, `admin_events` *(must connect with `--db simplepractice_events_pr` to avoid ERROR 1253!)*
  - Also available: `reporting_api_pr`, `monarch_pr`, `simplepractice_messaging_pr`, `simplepractice_video_pr`, `meta`
- **Critical SQL gotchas:**
  - **ID mapping between EHR and SSO:** `sso_account_pr.users.cognito_username = simplepractice_pr.users.account_uuid`. EHR `user_id` ≠ SSO `user_id`!
  - **Email join collation:** Joining `simplepractice_pr.users.email` to `sso_account_pr.users.email` requires `COLLATE utf8mb4_general_ci` on both sides.
  - **OAuth token join:** `oauth_access_tokens.resource_owner_id` joins to `global_practitioners.id` (where `global_practitioners.user_id = users.id`), **NOT** directly to `users.id`!
  - **Reserved word:** `signal` is reserved in MySQL 8 (do not use as alias).
  - **Masked columns:** `clients.first_name`/`last_name` are masked (`*`); `client_portal_client_accesses.email` is a stable 40-char hash (good for distinct counts, not readable); `simplepractice_events_pr.audit_attributes.data` is NULL (masked — you can see *that* a record was updated, by whom, and when, not *which field* changed).
  - **Unindexed timestamps (avoid 120s timeout):** `clients.created_at` and `email_events.created_at` are not indexed — always bound queries by an `id` range first (`SELECT MIN(id), MAX(id)` or binary-search recent IDs; chunk `email_events` in ≤250k ID slices).
  - **Today ≠ Incident Day:** `users.two_step_enabled`, `users.current_sign_in_ip`, `practices.name`, and roles reflect **current** state, not the state on the day of an incident. Always check change timestamps and `simplepractice_events_pr.audits`.

---

## 5. Bugsnag MCP

- **Key projects:**
  - `Account (Production)` (SSO): project ID `6318cfcc6f9c3c0011a0928c`
  - `Webapp (Production)` (EHR): find via `bugsnag_list_projects`
- **Retention trap:** Bugsnag retains individual events for ~60 days. Do not confuse the oldest retained event date with when an error started — check `first_seen` and corroborate with 1-year Datadog APM metrics.
- **Filtered metadata:** Keys containing `key` (e.g. `response_keys`) are automatically replaced with `[FILTERED]`.

---

## 6. Tableau MCP (`https://mcp.tableau.com`, site `simplepractice`)

- **Permissions:** Read-only. `query-datasource` / metadata calls fail without `VizqlDataApiAccess` — **use `get-view-data`** instead (returns daily aggregated CSV, ~1 MB; save to file or inspect summaries).
- **Known Workbooks & View LUIDs:**
  - Workbook **LOGIN EVENT ACTIVITY OVERVIEW**: `15635216-e225-4604-b872-4deea1a8054d` (Project: Practice Management, daily refresh, data since 2026-08-19)
    - `LOGIN FLOW ACTIVITY OVERVIEW`: `40a2bfd3-93fc-4cd8-8bbb-8aa20e515612`
    - `ERROR ACTIVITY OVERVIEW`: `6e5fda00-25cd-4692-acbf-4dfda6be5af3`
    - ~~`USER LOGIN ACTIVITY OVERVIEW`~~: **DO NOT OPEN** (per-user personal data)
  - View **2FA OVERVIEW**: `aa4d9ce3-d066-4316-9efd-a3a43bf3de53`
- **Filter trap:** Pass `viewFilters: {"TWO_STEP_ENABLED": "true"}` or `"false"`. Display labels like `"2FA ENABLED"` are **silently ignored without error** — always verify the output row count / byte size actually changes between filtered and unfiltered calls.

---

## 7. LaunchDarkly, GitHub (`gh`), Linear, Notion & Staging (`tr01`)

- **LaunchDarkly:** Project `default`, environments `production`, `staging`, `development`. Check `search-change-history` when metrics shift gradually with no matching deploy.
- **GitHub (`gh`):** Local git clones may be shallow (`git log`/`git blame` lie at the boundary commit). Use:
  ```bash
  gh api repos/simplepractice/sp-sso-account/commits -f sha=master -f path=<file> -f since=<ISO>
  ```
- **Linear:** Workspace `simplepractice`, prefixes `IDT`, `PROD`; project **Spam Incidents**. Always search (including canceled/archived issues) before assuming something is new. Read-only unless explicitly asked.
- **Notion:** Contains *Identity & Trust: Holiday On-Call Plan*, 2FA cohort rollout pages, and preservation notes.
- **Staging `tr01` (`kubectl`):** Shared environment — other teams deploy branches on top of `staging`. Always verify deployed commit before debugging a flag:
  ```bash
  kubectl --context teleport-staging-main -n tr01 get deploy sp-sso-account simplepractice \
    -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.template.spec.containers[0].image}{"\n"}{end}'
  # Tag format: backend-tr01.<epoch>-<sha7>
  ```
