# Start here

This repo is my skills library and the directory every session starts in. The work happens in the **target**: the repo I name after this. This file routes the session; `README.md` is the repo map and the install/vendor guide.

## 1. Pin the target

<!-- kit:rules:begin id=pin-target -->
- **R-201** The first repo or path I name is the target; the rest of the message is the brief. Resolve a bare name on disk and confirm the path when more than one matches. If the request is code, research, or operations work and no target is named, ask for one. A request about skills, this repo, or its vendors has this repo as the target. Done when: you have said the target path and the outcome back to me in one line. Ask before acting when the outcome is unclear.
<!-- kit:rules:end -->

## 2. Read the target's rules first

<!-- kit:rules:begin id=read-rules -->
- **R-202** Instructions load from this workspace and its parents, so a repo outside it does not bring its own. Read the target's instruction file (`AGENTS.md`, or `AGENT.md`/`CLAUDE.md` when that is what it has), its README or project map, and its branch plus `git status`. Inside the target, its rules outrank this file. Done when: you can state the target's branch, build/test command, and any rule that changes how you work. Surface a conflict with my request before editing.
<!-- kit:rules:end -->

## 3. Load the matching skill

<!-- kit:rules:begin id=load-skill -->
- **R-203** Skills hold the procedures for work I repeat. Load the matching `SKILL.md` with the `skill` tool when it is advertised; otherwise read it from `own/` or `vendor/` by matching its `description:` (`archive/` holds retired skills; do not load them). Load `writing-for-agents` before writing a skill or agent instructions, and `opencode` before answering OpenCode questions. Done when: the matching skill is read, or you have established that none applies.
<!-- kit:rules:end -->

## 4. Work in the target

<!-- kit:rules:begin id=work-target -->
- **R-204** Make edits and run commands in the target. Follow its commit and branch rules; when it is silent, leave the work uncommitted and report. Ask before spending money, using paid capacity, deleting data, or changing a remote. Done when: the change is made and verified the target's way, and the report names what changed, how it was checked, and what remains.
<!-- kit:rules:end -->

## 5. Maintain this repo when it is the target

<!-- kit:rules:begin id=maintain-repo -->
- **R-205** Read `README.md`: it covers `install.sh` (links every skill into `~/.claude/skills`), adding a skill, and vendor updates. A vendored file changes only with its edit noted in that vendor's `VENDOR.md`.
<!-- kit:rules:end -->

