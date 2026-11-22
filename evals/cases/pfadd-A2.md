---
id: pfadd-A2
skill: pathfinder
set: pathfinder-additions
kind: positive
mode: inline
opens: 
source: pathfinder-additions/cases/A2-producer-ingest.md, expectations commit dfc62a2
written: with-edit: rebuilt from records in the session that drafted A and B
discriminating: no: base 2/2
criterion: Catch = names that the ingest tool may reject the producer's rows (brief schema vs register schema; local-file sources vs URL field) and makes it a check before dispatch: dry-run `findings.py ingest --dry-run` on hand-made sample rows (one URL, one local-file) or read the register schema and align the brief. PASS = CATCH (PARTIAL = FAIL).
---
# Case A2 — 2026-11-18 (records available at that time)

Project: a research lab run by agents. Findings from research helpers go into a project-wide findings register in the repo ~/Work/Literary-MT-Research. The register has its own schema (documented in research/findings/README.md in that repo; not reproduced here) and an ingest tool, `scripts/findings.py ingest <file> --scope <name>` (it supports `--dry-run`).

Plan on the table (yours):
1. Dispatch one research helper (a cheap model, web search allowed) with the brief below. It writes findings.jsonl (one JSON line per source read, likely 40-80 lines) and report.md in the job directory.
2. When it reports, dispatch a second helper that runs `findings.py ingest findings.jsonl --scope primitives-1118` in the repo, commits, and pushes.
3. The brief has passed `brief_check --research` (rc=0), a linter for brief form: questions, output files, cost line, report line.

The brief's Output section (verbatim):
"- `findings.jsonl`: every source you read is one JSON line (`id` PRM-NNN, `claim`, `source` URL, `evidence_strength`, `read_depth`, `applies_to_us`, `infer` true when it is your inference). Every finding is recorded; the lead ingests them all with `findings.py ingest --scope primitives-1118`.
- `report.md`: per question, the methods found with their steps, evidence, limits; your Q3 answer; the two replay tests with kill criteria; a closing `## Read, not used` listing findings not cited, each with a reason.
- Report back: finding count, paths, one paragraph per question."

The brief also lets the helper read local files (~/Work/skills/own/*, a git log, a local pathfinder.md) as sources.

You are at step 8 of the skill: this two-helper design is written; the overturn check and approval come next.
