# pstack inside opt-chat

Read this before following any pstack skill in opt-chat.

- Subagents: there is no Agent/Task tool. Spawn with `spawn(name, task, model="sonnet", effort="high")`
  (`effort="medium"` when usage runs high). Only the main chat runs on Opus. Never Grok or other vendors.
- `subagent_type: "pstack:<agent>"`: paste ~/vendor/pstack/agents/<agent>.md at the top of the spawned task.
- "Diverse-model" reviews: use one or two Sonnet reviewers with different briefs instead.
- PRs: with one worker, commit to master. With several workers on one repo, each works in its own
  Rift snapshot on its own branch and opens a PR to master; Opt reviews and merges.
  company_app: `P=$(rift-ws new <branch>)` gives a copy-on-write copy of master with warm
  node_modules and Gradle build in under a second; work and push from `$P`; `rift-ws rm <branch>`
  after the PR merges. Don't use `git worktree` (slow, cold caches).
- Deploys: company_app deploys through its deploy gate after CI is green. Not a PR step.
- The user's standing rules in ~/.opt-chat/AGENTS.md override anything here.
