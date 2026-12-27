---
name: report-skill-issue
description: Use mid-project when a shared skill was ignored, missed, missing, or failed to prevent a concrete incident. Capture a sanitized seed, deduplicate it, and return to project work without editing the skill.
---

# Report a Skill Issue

Capture the failure as evidence for the next [whole-corpus reconciliation](../distill/SKILL.md#whole-corpus-check). Do not hot-patch shared skills or prescribe a one-file fix from this project.

1. **Deduplicate first.** Search open issues in the skills tracker by failure class and mechanism, using only sanitized search terms. A match gets a witness comment, not a new seed issue. If lookup is unavailable, keep the draft private and mark deduplication pending.
2. **Write a private draft** using the [seed template](../../.github/ISSUE_TEMPLATE/skill-seed.md). Keep these six fields for a comment too:
   1. Verbatim complaint with private details redacted.
   2. Pinned skill SHA, `used|ignored|missed|missing`, and `file:line` witness (failed trigger/expected location if missing).
   3. Root cause or observed failure mechanism; label hypotheses.
   4. Aftermath or cost.
   5. Adjacent clean control where the rule should stay quiet.
   6. Candidate affected siblings (non-binding, not a patch plan).
3. **P0 public-repo privacy gate.** Strip private names, paths, IDs, credentials and raw logs from the exact title and body. Run `skills-check-public <draft>`. Exit 0 with "only general shapes were checked" is incomplete unless the owner explicitly confirms no private-terms list exists; otherwise confirm the list was read. Use `gitleaks --help` and the selected command's `--help` to find the installed single-file scan and redaction flags. Run a redacted scan on the same draft. Both checks must clear; keep failures and raw scanner output private.
4. **Publish only with authorization** per [principles](../principles/SKILL.md#act-vs-ask). Unattended or unapproved runs save a private local draft only. If authorized and clear, update the matching issue or open one seed issue. Then stop the skills-side work and return to the project.

## Done when
One deduplicated, screened seed is recorded, or the private draft names the unmet gate. No shared skill was edited.
