# skills

Every personal and vendored agent skill I use, in one private repo, installable on any machine.

| Path | What | Upstream |
| --- | --- | --- |
| `AGENTS.md` | Session router: start here, name the target repo | none |
| `own/` | My skills, including Literary MT research workflows | none |
| `vendor/pstack/` | pstack, Claude Code port | `UPSTREAM` in the dir, local edits in its `VENDOR.md` |
| `vendor/mattpocock/` | Matt Pocock's skills | `UPSTREAM` in the dir, local edits in its `VENDOR.md` |

## Literary MT research skills

These four skills were adapted from the focused ARS-Codex fork and are stored as personal skills under `own/`:

- `own/literary-mt-research/` — project-aware research routing and session handoff.
- `own/literary-mt-source-verification/` — primary-source, dataset, model, and claim verification.
- `own/literary-mt-evidence-synthesis/` — evidence synthesis, contradictions, and decision implications.
- `own/literary-mt-experiment-design/` — reader-centered, falsifiable experiment design and authorization boundaries.

The Literary-MT-Research repository remains the source of truth for project state, claims, evidence, decisions, and experiment records. These skills provide reusable procedures; they do not duplicate project records.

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

The Literary MT skill files use the portable Codex `SKILL.md` format. The
current installer targets Claude Code only; add a Codex destination separately
if you want this repository to install them into Codex automatically.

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
