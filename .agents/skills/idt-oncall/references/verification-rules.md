# Verification & Zero-PHI Rules (Mandatory Before Reporting)

Apply these rules to **every** on-call update, incident report, Linear ticket/comment, or summary drafted for Fraud/Risk, Security, Compliance, Customer Support, or Engineering Leadership. Unverified claims drive Legal and customer-notification decisions — **"we don't know yet"** is always better than a wrong fact.

---

## Part 1: Zero-PHI Rules (No Exceptions)

At SimplePractice, **any client/patient data is PHI** (including just a name or email). Some production logs accidentally contain PHI (e.g., Stripe error bodies and SendGrid events in Logz.io).

- **Default to aggregates, counts, and IDs** across Logz.io, Datadog, CloudWatch, Data Lake, and Tableau.
- **Logz.io:** When inspecting individual rows, restrict `_source` strictly to non-personal fields (`@timestamp`, `clientip`, `http_host`, `http_verb`, `http_path`, `http_status_code`, `user_agent`, `container.name`, `user_id`, `time_duration`).
  - **NEVER pull into context:** Stripe `json_body.error`, SendGrid `email`, DrFirst `body`, or postfix recipient lines.
  - To inspect payload structure, use `exists` aggregations or key names only — never values.
- **CloudWatch SNS:** Group by `delivery.providerResponse` / status only; never print destination phone numbers.
- **Tableau:** Never open `USER LOGIN ACTIVITY OVERVIEW` (per-user data). Use aggregated overview views only.
- **Data Lake:** Never select client names, emails, or clinical fields. Export IDs only when building containment CSVs.
- **Corporate laptop safety:** Never run `curl` against `torproject.org` (Jamf Trust blocks it and sends a security threat alert). Use `whois <ip>` or ask Security.

---

## Part 2: 17 Mandatory Checks Before Making Any Claim

1. **Verify every count and every "all" / "none" row by row.** If you write "all 22 accounts were admins", open all 22 rows and verify each one.
2. **Today's DB state is NOT incident-day state.** For `two_step_enabled`, roles, password, email, and `practices.name`, always state the date of the snapshot and check when it last changed (a user who has 2FA today may have enabled it *after* the attack).
3. **Read every branch of the controller before interpreting an HTTP status code.** Example: `302` on `POST /accounts` can be either a failed login OR a successful direct login; `302` on `GET /frontend/exports/<id>/download` can be either a signed download URL OR a redirect back when not ready.
4. **"No evidence of X" MUST state where you looked.** Always include: exact fingerprint/query, exact UTC date range, exact source, and whether the source is complete or sampled.
5. **A sample never proves absence.** Datadog retained spans (~50% SSO, ~20% slow EHR) can prove *"seen"*, never *"did not happen"*. Absence requires an unsampled source (Logz.io or Data Lake).
6. **Attributing an IP, browser, or device requires independent signals.** Check multi-day/weekday history, login success rate, user roles, and `admin_users` ("Log In As") before calling an IP "attacker" or "legitimate".
7. **State the window checked and look BEFORE the first known date.** Attacks often have reconnaissance or earlier credential-stuffing waves days before the visible spam burst.
8. **Always label identifier types next to every number.** Never write bare IDs — always write `practice_id 123`, `ehr_user_id 456`, `sso_user_id 789`, or `account_uuid <uuid>`.
9. **Double-check calendar dates, weekdays, and holidays.** Run `date` / check the calendar before naming a day of the week or holiday.
10. **Tag every number with its source and accuracy.** Data Lake & Datadog APM metrics = exact; Logz.io aggregations = approximate; Datadog spans = floor (sampled).
11. **Re-read prior updates before sending a new one.** If a new finding contradicts something stated earlier, list it explicitly under **Corrections to earlier updates** — never let contradictory statements stay live.
12. **Try to falsify your conclusion with a second source.** Single-source conclusions or inferences must be labeled **Probable** or **Unproven**, never stated as confirmed fact.
13. **Verify first, draft stakeholder message second.** Do not fire off a Slack/Linear message in the same breath as discovering a raw signal; finish cross-checks first, and never post externally without explicit human approval.
14. **Reassuring claims require the exact same proof as alarming ones.** *"No data was accessed"* or *"at most N requests"* demands the same complete-source evidence as *"exfiltration occurred"*.
15. **Permission or security-gap claims require end-to-end reproduction.** Reading a Pundit policy method or permission-matrix row is a *candidate*, not a finding — strong params / `permitted_attributes` may silently drop the field while returning `200`. Prove with a real request + DB effect + positive control.
16. **Never open a Linear ticket claiming a bug/gap before reproducing it.** If unconfirmed, keep it local or explicitly title/label it as *"Possible — unconfirmed"* with what remains to test.
17. **When correcting a mistake, do not replace it with another unverified inference.** If you debunk a claim, mark the replacement explanation as *"most likely (inferred)"* and name the exact record (e.g. production audit ID) that would prove it.

---

## Part 3: Standard On-Call Update Template

Use this structure when summarizing an investigation for the engineer or drafting a handoff/update:

```markdown
## Summary (UTC window: YYYY-MM-DD HH:MM – YYYY-MM-DD HH:MM)
[2–3 sentences: what happened, current containment state, whether escalation is needed.]

## Verified Claims
| Claim | Status | Source & Window | Exact / Sample |
|---|---|---|---|
| e.g., 12 practices created >10 clients/min | Proven | Lake `simplepractice_pr.clients`, 2026-12-24 14:00–16:00 UTC | Exact |
| e.g., Export `<id>` signed URL delivered | Probable | Logz.io `clientip:<ip>` + Lake `exports` + controller code | Exact logs / inferred transfer |
| e.g., Full 18 GB transfer completed | Unproven | Requires S3/storage access logs (not reachable here) | N/A |

## Affected Identifiers (No PHI)
- `practice_id`: ...
- `ehr_user_id` / `account_uuid`: ...
- `clientip` (attributed): ...

## What We Do Not Know Yet
- [Explicit gap 1 — and which source/team can close it]
- [Explicit gap 2]

## Corrections to Earlier Updates
- [None — or explicit bullet correcting any earlier statement]

## Recommended Next Steps / Handoff
1. [Containment / escalation action]
2. [Evidence preservation note — do NOT delete records without Compliance sign-off]
```
