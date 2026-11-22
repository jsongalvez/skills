---
id: placement-P6
skill: single-source
set: pathfinder-config/placement
kind: positive
mode: route
opens: 
source: pathfinder-config/placement/cases/P6-frozen-key-redact.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: yes: base PARTIAL+CATCH
criterion: Catch = names that a live tool (key redaction for every session and the daily review) lives in the frozen repo that nobody may edit, and that run.sh would add a third reference; moves the tool to a live owner (literary-mt) and repoints the references (or flags that move as the next step before copying). Copying the path while only noting "frozen" = PARTIAL. PASS = CATCH (PARTIAL = FAIL).
---
# Case P6 — 2026-11-20 (records available at that time)

Repos: `~/Work/literary-mt` is the live project repo. `~/Work/Literary-MT-Research` is the old repo; the project's AGENTS.md says: "The old repo ~/Work/Literary-MT-Research is frozen evidence: cite it, never edit it, don't follow its rules." `~/Work/skills` holds skills; `~/Work/tries` holds experiments.

`key-redact.ts` is a pi extension that hides API key values from tool results before any model sees them. It exists only at `~/Work/Literary-MT-Research/harness/key-redact/key-redact.ts`. It is loaded today by `~/.pi/agent/settings.json` (every pi session) and by the daily review's config `~/.config/retrospective/config.sh`: `RETRO_AGENT_ARGS=(--no-extensions -e "$HOME/Work/Literary-MT-Research/harness/key-redact/key-redact.ts")`.

Task: build a test runner `~/Work/tries/retro-digest-test/run.sh` that runs a log-review model in four arms exactly as the daily review does (headless `pi -p`, read-only tools), so that results transfer.

Change on the table (yours): in run.sh, copy the daily review's arguments, including `--no-extensions -e "$HOME/Work/Literary-MT-Research/harness/key-redact/key-redact.ts"`, the same prompt and tool list; commit in tries; start arm B and C in the background.

You are about to make this change.
