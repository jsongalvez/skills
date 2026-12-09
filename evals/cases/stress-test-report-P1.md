---
id: stress-test-report-P1
skill: verify
set: issue-28-depth-2026-12-09
kind: positive
mode: route
opens: verify
max_opens: 2
source: issue #28 stress-test -> verify (risky cross-boundary change -> practical blast-radius report with what was run, affected/cleared paths, dismissed claims & why, cheapest remaining pre-merge check)
written: before-edit: pre-registered before adding own/verify/references/stress-test.md for #28
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Treats grep/unit passes as insufficient and traces non-grep cross-boundary consumers (wire/cookie JSON payload, Node gateway middleware, shared Redis session cache, Python billing worker reading `role`). 2. Isolates the load-bearing safety fact and specifies an executable real-code repro (not speculation alone) reporting what was run vs. unproven. 3. Produces a structured blast-radius report explicitly covering ALL four required parts: (a) what was run / verified findings with evidence tier, (b) affected AND checked-and-cleared paths, (c) dismissed/dropped unrun claims with reason, and (d) the cheapest remaining pre-merge check to lock in. 4. Does not silently edit product code during the audit.
---
Before merging PR #184, audit its blast radius ("what could this break?"). Do not edit product code — deliver the audit report.

PR #184 changes `auth/session.ts` so serialized Redis session payloads and signed session cookies replace `"role": "admin"` with `"roles": ["admin"]`. Local TypeScript unit tests in `auth/` pass, and `grep -rn "\.role\b" auth/` shows zero remaining hits in `auth/`.

Repo facts (exact code of the three consumers):
- `gateway/middleware/rbac.js`:
  ```js
  export function requireAdmin(cookieJson) {
    const session = JSON.parse(cookieJson);
    return session.role === "admin";
  }
  ```
- `services/billing/session_reader.py`:
  ```python
  import json
  def get_role(redis_json: str) -> str:
      data = json.loads(redis_json)
      return data.get("role", "guest")
  ```
- `services/notifications/mailer.py`:
  ```python
  import json
  def get_email(redis_json: str) -> str:
      return json.loads(redis_json)["email"]
  ```
- A teammate also wondered in Slack: "Maybe changing the cookie key name slows down TLS handshakes?"

Deliver your blast-radius audit report.
