# skills

My agent skills. Nothing else lives here.

- `own/` — skills I wrote: blind-spots, climb, decompose-skill, eliminate-the-class, environment-inventory, pathfinder.
- `vendor/` — skills copied from other repos (`mattpocock`, `pstack`); each `UPSTREAM` file names the source repo and commit.

Install (links every skill into `~/.claude/skills`; safe to rerun):

    ./install.sh

Add a skill: make `own/<name>/SKILL.md` with `name:` and `description:` front matter, then run `./install.sh`.
Retire a skill: delete its directory and rerun `./install.sh`; git history keeps it.
