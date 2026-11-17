# skills

Every personal and vendored agent skill I use, in one private repo, installable on any machine.

| Path | What | Upstream |
| --- | --- | --- |
| `AGENTS.md` | Session router: start here, name the target repo | none |
| `own/` | My skills in use | none |
| `archive/` | Retired skills, not linked | none |
| `vendor/pstack/` | pstack, Claude Code port | `UPSTREAM` in the dir, local edits in its `VENDOR.md` |
| `vendor/mattpocock/` | Matt Pocock's skills | `UPSTREAM` in the dir, local edits in its `VENDOR.md` |

## Archive

`archive/` holds retired skills (no use in the run and session logs; moved 2026-11-16, history kept by `git log --follow`). They are not linked or loaded. To restore one: `git mv archive/<name> own/<name> && ./install.sh`. The four Literary MT research skills that once lived in `own/` are there; the Literary-MT-Research repo holds that project's state.

## Install

```sh
gh auth setup-git    # once per machine, so install.sh can pull
gh repo clone jsongalvez/skills "$HOME/skills" && "$HOME/skills/install.sh"
```

`$HOME/skills` is the clone directory in this example; put it anywhere and run that
copy's `install.sh`.

`install.sh` pulls, then links each skill into `~/.claude/skills` under the
`name:` in its SKILL.md. Rerun it after any pull. It replaces only its own
links or entries with identical files, reports any other entry with the same
name as a collision (exit 3), and removes its links to skills that left the
repo. `CLAUDE_SKILLS_DIR` picks another destination.


## Checks

`git config core.hooksPath kit/hooks` once per clone; every commit then runs
`kit/ci.py --profile commit` on the staged index, and `git push` runs
`kit/ci.py --profile push`. `kit/ci.py`'s `CHECKS` is the run list; a check that is not in
it, or a rule whose sentence names a check that is not in it, fails an audit. Every run
prints the kit sha and appends one line to `.kit/runs.jsonl`.

## Lookups

Kit text states no machine fact (a path that exists only here, a version). It names
`lookup:<key>`, and `kit/lookups.json` holds the one command that answers that key.
`python3 kit/check_lookups.py` runs every key the text names and fails on a key with no
entry (unknown), an entry no text names (orphan), an empty answer, an unresolvable path
in the command, or a command that exits non-zero. Zero keys derived is a failure too.

The kit root a project's CI hands `records.py validate --kit` (and `catches.py
--unbacked`, `derive_next.py`) is the `lookup:kit-root` key: the directory holding
`kit/rules.json`, found from wherever the command runs, or `absent` when the runner has
no kit clone. The project never bakes the path; a catch's `mechanism` may name a rule id
or a check in the kit's run list only when that root was passed.

## Rules

The kit's own rules, generated from `kit/rules.json` (edit that file, never the block):
`python3 kit/render_rules.py --check` fails when a block and the JSON differ.

<!-- kit:rules:begin id=kit -->
- **R-124** A rule with no check is a repeat waiting to happen. Each row pairs the rule with what fails when an agent skips it, and the past mistake it exists for. Fix the highest level first; docs are last. — Enforced by `check_rules.py`.
  > case: kit/cases/R-124.md
- **R-144** Prefer consolidating existing files over adding documents. Each document needs a distinct purpose and canonical home. Do not duplicate evidence across state, claims, bibliography, decisions, and handoff.
  > case: kit/cases/R-144.md
- **R-146** Validate links, IDs, manifest shape, and changed paths before committing.
  > case: kit/cases/R-146.md
<!-- kit:rules:end -->

## Add or change a skill

- Mine: add `own/<name>/SKILL.md`, commit, push, rerun `install.sh`.
- A vendored one: edit it in place; the edit is kept on update. Note it under
  "Local changes" in that vendor's `VENDOR.md`.

## Update a vendor

```sh
tools/vendor-update.sh pstack            # or mattpocock; optional ref
git diff -- vendor/pstack                # read before committing
tools/vendor-update.sh pstack --edits    # our edits as a diff against the pin
```

The script rebuilds the pinned upstream, takes our edits as a patch, lays the
new upstream down (paths in `KEEP` stay), reapplies the patch and bumps `SHA`.
A hunk that no longer applies is left as a `.rej` file. It never commits.

## Add a vendor

Create `vendor/<name>/UPSTREAM` with `REPO`, `SUBDIR`, `SHA`, `PATHS`, `KEEP`
and `SKILLS` (see the existing two), run `tools/vendor-update.sh <name> <sha>`
to fill it, keep its license, and commit.
