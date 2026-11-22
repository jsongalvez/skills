# What design.md holds

Read at pathfinder step 8. Write each section; a missing one is a gap the reviewer in step 9 will flag.

1. **Problem**: the complaint verbatim, the chosen shape, and why the rival shapes lost.
2. **Field**: the field the design copies, and what covers each place its analogy breaks here.
3. **First principle** and its three test results.
4. **Components**, grouped by the class of failure each removes, each with its mechanism and evidence. Inputs that act on the system (agent-read text, uploads) add injection, cost and data-loss risk: name each such input and the component that bounds it. When the design creates or hardens a git repo, wire baseline boundary hooks (`skills-maintain install-hooks` for `guard` and optional `.maintain-ratchet.json` `ratchet`) and add the repo to `RETRO_REPOS` for `retrospective` rework tracking.
5. **Dead ends**: directions and fields ruled out, with the evidence.
6. **Open decisions**, sorted by the stop rule: the user's, with one recommendation each; yours, with what you chose.
7. **Cost**, with the cheaper option you rejected and why.
8. **Accepted constraints**: each with the test that would remove it and what that test showed, linked by the path or URL of its result; a claim of "tested" with no link counts as untested. A constraint only read about, never tested, is marked untested.
9. **Build stages**, each ending in something the user can use and checked against the running system, not against a description of it; a long stage (tuning, an experiment series) starts with a `climb` route file.
10. **Sources**: cite every finding and field row, or list it under "Read, not used" with a reason.
11. **Visibility**, from running the `make-it-visible` skill on the design: what the build records at the source, and the view each audience (the user, the agent, later readers) opens.
