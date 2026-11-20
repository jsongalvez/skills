# skills

My agent skills, plus `principles.md`: why each line of the always-loaded Moments list (the one routing list, in `~/.pi/agent/AGENTS.md`) exists.

- `own/` — skills I wrote: climb, decompose-skill, eliminate-the-class, environment-inventory, field-map, loose-ends, make-it-visible, pathfinder, retrospective, single-source.
- `machine-AGENTS.md` — machine rules + Moments list; pi loads it via symlink `~/.pi/agent/AGENTS.md`.
- `vendor/` — skills copied from other repos (`mattpocock`, `pstack`); each `UPSTREAM` file names the source repo and commit.

Install (links every skill into `~/.claude/skills` and sets `core.hooksPath` to `.githooks`; safe to rerun):

    ./install.sh

Add a skill: make `own/<name>/SKILL.md` with `name:` and `description:` front matter, then run `./install.sh`.
Retire a skill: delete its directory and rerun `./install.sh`; git history keeps it.
