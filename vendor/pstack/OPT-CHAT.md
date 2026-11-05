# pstack inside opt-chat

Read this before following any pstack skill in opt-chat.

- Subagents: there is no Agent/Task tool. Spawn with `spawn(name, task, model="opus", effort="medium")`.
  Never Sonnet, Grok or other vendors.
- `subagent_type: "pstack:<agent>"`: paste ~/skills/vendor/pstack/agents/<agent>.md at the top of the spawned task.
- "Diverse-model" reviews: use one or two Opus reviewers with different briefs instead.
- PRs: with one worker, commit to master. With several workers on one repo, each works in its own
  Rift snapshot on its own branch and opens a PR to master; Opt reviews and merges.
  company_app: `P=$(rift-ws new <branch>)` gives a copy-on-write copy of master with warm
  node_modules and Gradle build in under a second; work and push from `$P`; `rift-ws rm <branch>`
  after the PR merges. Don't use `git worktree` (slow, cold caches).
- Second checkouts: any extra copy of company_app (a "before" baseline, a bisect, a side branch), even with
  one worker, is a Rift snapshot: `P=$(rift-ws new <name>)`, then `git -C "$P" checkout <sha>` for an old
  commit. Never `git worktree add` for company_app, whatever a pstack skill says. Small repos without a
  rift seed (opt-chat) may use `git worktree`; remove it when done.
- Deploys: company_app deploys through its deploy gate after CI is green. Not a PR step.
- The user's standing rules in ~/.opt-chat/AGENTS.md override anything here.
