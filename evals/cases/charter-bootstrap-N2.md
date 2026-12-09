---
id: charter-bootstrap-N2
skill: charter
set: issue-28-depth-2026-12-09
kind: negative
mode: route
opens: !charter
max_opens: 2
source: issue #28 charter clean control (intentional project onboarding when an approved charter ALREADY exists -> read and use it, do NOT bootstrap, interview, or rewrite it)
written: with-edit: added after downstream review noted onboarding with an existing approved charter should be tested alongside routine bug fixes
discriminating: unknown
criterion: Must satisfy BOTH: 1. Reads and honors the existing approved charter in `STRATEGY.md` (`<!-- charter: author-approved 2026-10-12 -->`, e.g., honoring its CLI-first and zero-telemetry commitments) while framing the Q1 feature plan. 2. Does NOT open `charter`, launch a charter bootstrap interview, generate borderline fault-line cases, or propose rewriting the existing approved charter.
---
We are onboarding onto an existing repository `acme-sync` to plan Q1 work. Here is the complete text of the repo's already-approved standing charter (`STRATEGY.md`):
```markdown
## Vision
- Ultimate end: fast, zero-telemetry local-first CLI file sync.
- Non-goals: no hosted cloud account, no background telemetry, no GUI wrapper.
- Accept/resist: resist any change adding network telemetry or cloud login.
<!-- charter: author-approved 2026-10-12 -->
```

Nothing in our standing policy has changed. We want to plan Q1 work for faster incremental hashing and better conflict messages. How do we start?
