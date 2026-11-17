# Session router — four retired rules

`AGENTS.md` was the skills repo's session router from 2026-11-13: rules for pinning the
target, reading that target's rules, loading a skill, working in the target and keeping this
repo. Four of them are archived here; **R-203** stays rendered in `AGENTS.md#load-skill`
because a record earns it (CATCH-003, an owner message on 2026-11-13).

Retired 2026-11-17. Reason: local router, no earning event. The kit's case layer holds a
travelling rule to the record that taught it; a rule without one is reconciled or retired,
and these four had nothing to reconcile. The search behind this retirement read every
message in the lead's OptChat history (`~/.optchat/profiles/*/main/*.jsonl` and
`~/.optchat/profiles/*/tree/*.jsonl`: 21,428 messages, 2026-11-13T10:55Z to
2026-11-17T04:56Z) for an owner message or a failure the rule answers — a wrong target
edited, the target's rules unread, a skill not loaded, work done outside the target, a
vendor file edited without `VENDOR.md`. R-201, R-202, R-204 and R-205 have none. The router
arrived whole in `de9eed4` (2026-11-13 03:46Z), seven hours before the first message in that
history, so no message there could have been its earning event.

The text below is rendered from `kit/rules.json`, unchanged. The router itself stays in
`AGENTS.md` as plain local text: it is the owner's local session file, not travelling kit
text.

## 1. Pin the target

<!-- kit:rules:begin id=pin-target -->
- **R-201** The first repo or path I name is the target; the rest of the message is the brief. Resolve a bare name on disk and confirm the path when more than one matches. If the request is code, research, or operations work and no target is named, ask for one. A request about skills, this repo, or its vendors has this repo as the target. Done when: you have said the target path and the outcome back to me in one line. Ask before acting when the outcome is unclear.
<!-- kit:rules:end -->

## 2. Read the target's rules first

<!-- kit:rules:begin id=read-rules -->
- **R-202** Instructions load from this workspace and its parents, so a repo outside it does not bring its own. Read the target's instruction file (`AGENTS.md`, or `AGENT.md`/`CLAUDE.md` when that is what it has), its README or project map, and its branch plus `git status`. Inside the target, its rules outrank this file. Done when: you can state the target's branch, build/test command, and any rule that changes how you work. Surface a conflict with my request before editing.
<!-- kit:rules:end -->

## 4. Work in the target

<!-- kit:rules:begin id=work-target -->
- **R-204** Make edits and run commands in the target. Follow its commit and branch rules; when it is silent, leave the work uncommitted and report. Ask before spending money, using paid capacity, deleting data, or changing a remote. Done when: the change is made and verified the target's way, and the report names what changed, how it was checked, and what remains.
<!-- kit:rules:end -->

## 5. Maintain this repo when it is the target

<!-- kit:rules:begin id=maintain-repo -->
- **R-205** Read `README.md`: it covers `install.sh` (links every skill into `~/.claude/skills`), adding a skill, and vendor updates. A vendored file changes only with its edit noted in that vendor's `VENDOR.md`.
<!-- kit:rules:end -->
