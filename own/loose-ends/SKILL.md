---
name: loose-ends
description: Use when you are about to end a turn or report work as done after spawning jobs, writing files or making promises, or when the user asks what is running, where something landed or what was forgotten. Gives every background job, helper run, uncommitted or unpushed change, promised next step and held item a closed status read from files, git, processes and CI, not memory.
---

# Loose ends: close every one from evidence

Work leaves things behind: a job still running, a helper's report nobody read, a branch never pushed, "I'll fix that next" in a message three hours ago. Memory and summaries lose them, and a summary that says "done" hides them. This skill lists every loose end and gives each a status read from an **artefact** (a file, a commit, a process, a CI run) that anyone can re-read now.

A single question ("what does that ID mean?") is a lookup, not this skill. An open item that needs a design goes back to pathfinder.

## Three principles

- **Derive, don't recall.** Read the state now from the artefact, not from what you or a report said happened. This is the only method that recovers an item nobody remembers. A report's own "done" is a claim, not evidence; when a stored status disagrees with the artefact, print both.
- **Naming is not use.** A file that lists an output (an index, a log, a to-do list) does not consume it. An output counts as used only when a later act cites it: a commit, a follow-up task brief, or a document that links it by a path that resolves. A file merely existing is not use either.
- **One holder per item.** Each open item has exactly one holder (you, a named job, or the user) and one next action. An item with two holders is nobody's; one with none is what this skill exists to find.

## Statuses

Every item gets exactly one of these. The set is closed so nothing sits in "not sure": a status you cannot derive is `UNKNOWN` with its reason (`explicit-states`).

| Status | Derived from | Closed by |
|---|---|---|
| `RUNNING` | the process or job is alive and has produced output recently | it ending |
| `DIED` | not alive, no final output or report, no record of stopping it | a stop note, or a rerun |
| `FAILED` | exit code, CI result or log says it failed | a fix, or `DROPPED` |
| `LANDED` | a commit that touches the paths the work names is on the branch (pushed, if it was meant to be) | — |
| `USED` | a later commit, task or document cites the output by a resolving path | — |
| `OPEN` | a promise ("next:", "TODO", "still needs", "will rerun") names something absent or unchanged; or the work wrote files nothing uses | doing it, or `ABSORBED`/`DROPPED` |
| `HELD` | waiting on a named, checkable condition (a date, another job, a file; includes parked or deferred items) | the condition becoming true |
| `RELEASED` | a hold whose condition is now true, with nothing started since | starting it, or re-holding with a new condition |
| `WAITING-ON-USER` | a question to the user, recorded with when it was asked | their answer |
| `ABSORBED` | a written note that it was folded into another live item, naming it | that item finishing |
| `DROPPED` | a written note with a one-line reason | — |
| `UNKNOWN` | no readable artefact | printed with the reason |

## Steps

### 0. Gate

Is there work whose state nobody can state from evidence: jobs since some point, a promise, a hold, "did anything come of it?" If one lookup answers it, answer it.

### 1. Scope

Name the window (since session start, since a commit, the last N hours) and the places to read. Typical sources, each with its lookup:

- **Repos:** `git status --porcelain`, `git stash list`, `git log --branches --not --remotes --oneline` (unpushed), `git worktree list`, `git log --since=<window> --name-only`.
- **Processes and jobs:** `ps -eo pid,etime,cmd` filtered to what you started; your harness's background-job list; job output files and their modification times.
- **Helper-agent runs:** wherever your setup writes their reports. In pi, sessions live under `~/.pi/agent/sessions/` (or the configured session directory).
- **Scratch:** temp dirs, scratch copies and test leaks your work made in the window (`find /tmp /mnt/data/scratch -maxdepth 1 -newermt <window start> -user "$USER"`, the run's work dir): each is yours to delete in step 3; say so in the report.
- **CI:** `gh run list --limit 20` if GitHub CLI is installed; skip and say so otherwise.
- **Promises and queue:** your own earlier messages and reports in this session, and the project's queue, open-jobs list (`litmt status`, `queue.md`), notes or task files (including any free next step unlocked by finishing work). Search for "next", "TODO", "later", "pending", "still", "will", "rerun", "waiting".

Done when: the window and every source are written down, and each unavailable source is listed as skipped with why.

### 2. Derive

Make one line per item: what it is, its age, its status, the evidence (command plus the output line, or a file path), and the next action if any. Read each promise's target now: does the named file exist, does it hold the promised content, did a commit touch it since?

Done when: every item has a status from the closed set and its evidence; every `UNKNOWN` prints why.

### 3. Close

For every `OPEN`, `RELEASED` and `DIED` item — and any free, pre-approved next step unlocked by finishing a job (a reported defect to fix, or the next ready task in the queue) — **issue the call to start it this turn before sending your report**; never end a turn idle saying nothing is running while ready free work waits. Otherwise write the closure that makes it a decision (`ABSORBED` into a named live item, `DROPPED` with a reason, or a question per `principles` "Asking him anything").

Done when: every open item has exactly one holder and one next action, and at least one ready free pre-approved next step has been started this turn if any exists.

### 4. Report

One screen, oldest first, "showing N of M" if you cut it. Each line: what (in plain words, no unexplained IDs), age, status, next action. Write the list to a file if the project has a place for notes, so the next session can start from it.

Use `plain-report` so internal codes and tool narration stay out of the reader's view.

## Example

End of a session that started a benchmark in the background and asked a helper to research caching libraries:

| Item | Age | Status | Evidence | Next |
|---|---|---|---|---|
| benchmark run | 2h | `DIED` | `ps` shows no process; `bench/out.log` stops mid-run, no summary line | rerun with the log kept; note why it stopped |
| caching research | 1h | `OPEN` | `notes/caching.md` exists; no commit or task cites it | read it now, decide, or drop with reason |
| `fix-timeout` branch | 40m | `OPEN` | `git log --branches --not --remotes` lists 2 commits | push, or ask the user (`principles` "Asking him anything") if the remote needs approval |
| "I'll add a test for the parser" | 30m | `OPEN` | no file under `tests/` touched since | write the test now |
| config cleanup | 10m | `LANDED` | commit `a1b2c3d` touches `config.yaml` | — |

## Signs the skill is not working

- `OPEN` items grow across sessions and nobody closes them: the skill runs but is not obeyed.
- A status disagrees with its evidence and nobody notices: the evidence column is not being read.
- It fires on ordinary "what is X" questions: narrow the description, not the method.
