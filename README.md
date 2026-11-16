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
gh repo clone jsongalvez/skills ~/skills && ~/skills/install.sh
```

`install.sh` pulls, then links each skill into `~/.claude/skills` under the
`name:` in its SKILL.md. Rerun it after any pull. It replaces only its own
links or entries with identical files, reports any other entry with the same
name as a collision (exit 3), and removes its links to skills that left the
repo. `CLAUDE_SKILLS_DIR` picks another destination.


## Checks

`git config core.hooksPath kit/hooks` once per clone; every commit then runs `kit/ci.py --profile commit`, which checks the staged `design.md`/`pathfinder.md` files (and the `Constraints` ledger of a staged `design.md`), prints the kit sha and appends one line to `.kit/runs.jsonl`, and `git push` runs `kit/ci.py --profile push`.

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
