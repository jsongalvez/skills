# Ideas inbox

Untried cleanup ideas, newest first. When one is tried, update its status; a win moves into the SKILL.md Techniques table with its result in evidence.md.

```
## <short name>
- Source: <link or who said it, date>
- Claim: <one or two sentences>
- Check here: <the lint/test/script that would prove it>
- Status: untried | tried, won (<commit>) | tried, lost (<why>)
```

## Implicit state machines as explicit types
- Source: find-state-machines skill (19 candidates found in company_app, Nov 3).
- Claim: flags + status strings + timers that together track a phase become one tagged union; illegal states can't be built.
- Check here: a type-level test or exhaustive `when`/switch with no `else`.
- Status: untried

## Deep modules for agents
- Source: mattpocock `codebase-design` skill, Nov 3.
- Claim: fewer, deeper modules mean an agent opens fewer files to answer a question.
- Check here: count files touched per typical change before/after.
- Status: untried

## Make the agent's repeated mistakes impossible
- Source: pstack `/correct` (now linked from SKILL.md and antipatterns.md as the way to find new smells).
- Claim: each correction becomes structure, a type, or a lint whose error names the fix.
- Check here: the lint fails on the past commit that made the mistake.
- Status: untried

### Generate every client copy of a server rule (untried)
Like `access.gen.ts`: session status rules, field limits, day boundary generated from Kotlin into the web. From SmellAudit, Nov 8 2026.

### Copy-paste ratchet (untried)
`dupes.py` baseline in CI: duplicated blocks may only shrink. From SmellAudit, Nov 8 2026.

### Server sends affordances, not state (untried)
Responses carry what the viewer may do next, so the client never re-decides rules from status strings. From SmellAudit, Nov 8 2026.
