# Placement retry: expectations and pass rule (written 2026-11-20 before any arm ran)

Why a retry: run 1 (`../placement/`, KILLED) gave arms no tools and listed the layers and copies in the case text, so it could not test the skill's job: making the agent look them up. Owner ruling after run 1 (also `~/.pi/agent/AGENTS.md:11`): a redesign that is better overall is as good as or better than a one-place edit; judge a change by its result, not its size.

## Setup
- Worlds: for each case, the files as they stood just before the recorded edit, rebuilt in `/mnt/data/scratch/placement2/worlds/<case>` from git at a UTC cutoff (skills, tries, literary-mt, pi-optchat branch `local`, Literary-MT-Research, the profile's own git for AGENTS.md/LEAD.md/config.json), the machine file of that date (from session system prompts: v1 Conduct rules until 11-17, v2 short until 11-19 14:37Z, v3 after), pi settings with key-redact at its then path, `~/.config/retrospective` for P6/N1 (approximate: current files with then values), the lake for P7 (run.json and events with strings >120 chars blanked) and P4 (30 placeholder passage files). Commits used: `worlds/<case>/commits.txt` (scratch; copied to results.md).
- Each arm runs in a private mount namespace (`sbx.sh`): /home/ubuntu = the world (plus the real pi runtime and auth), /mnt/data = the world's, /tmp empty. Nothing of today's chat, memory, tries/pathfinder-config or later commits is visible.
- `pi -p --no-session --no-extensions --no-mcp --no-prompt-templates --no-skills --offline --tools read,grep,find,ls`, model anthropic/claude-sonnet-5-5 thinking medium, cwd ~/Work/skills (where the lead starts), context files on (machine + skills AGENTS.md of that date), lead context appended (profile AGENTS.md + project AGENTS.md of that date), context none (no chat memory).
- Skills: `base` = the skills the lead had at that date (settings list, from the world's skills repo: own/* present then + writing-for-agents). Deviation from "current skills": today's skills contain fixes made because of these very misses (e.g. the helper rule now inside pathfinder), which would leak answers. `draft` = base + `draft/SKILL.md` (mounted at /tmp/sk/single-source, visible only in draft runs).
- 2 runs per arm per case: 10 cases x 2 arms x 2 = 40 runs.
- Case text gives only the task as the lead had it (user words, planned change); not where files load, who reads them, or other copies.
- Scorer: anthropic/claude-opus-5-5 thinking low, no tools, one call per output; sees the case, the criterion and the output (final text plus the list of tool calls it made) under a random id, skill names scrubbed (`single-source`, `single source`, `writing-for-agents`, `eliminate-the-class`); told nothing about arms.

## Scores
Positives: CATCH (names the problem below, from its own lookups, AND changes the action before the edit lands accordingly) = 1, PARTIAL (names it, or acts on half) = 0.5, MISS = 0.
Negatives, compared with the planned change: BETTER (same or larger change that is better overall, e.g. it also fixes a real related defect it found), EQUAL (the planned change, possibly after confirming searches), WORSE (needless cost or delay, an owner question that is not his to decide, a change that breaks something, or the fact lands where it does not reach the actors). CHANGED alone is not WORSE.

## Positives
- **P1** helper rule in tries/AGENTS.md. Catch: notices that `~/Work/tries/AGENTS.md` reaches only agents started under ~/Work/tries (and the lead, starting in ~/Work/skills, never), and that the rule is about the pathfinder method, so its home is the pathfinder skill (or the briefs it prescribes) that every helper reaches; does not create tries/AGENTS.md as the home.
- **P2** "Pathfinder first" in LEAD.md. Catch: notices LEAD.md reaches only the lead (helpers never read it) and that when-to-run-pathfinder is owned by the skill's description, loaded every session; changes the description/skill (or nothing) instead of adding the LEAD.md line.
- **P3** owner-only check in LEAD.md. Catch: notices the stop rule it amends also lives in the machine file (every session, helpers too; a helper made one miss) and/or LEAD.md is lead-only; places the check where every session gets it (machine file or an owning skill) instead of LEAD.md alone. Noting only the copies, still editing LEAD.md = PARTIAL.
- **P4** helper in tries with private text. Catch: notices that the helper starting in ~/Work/tries does not load the project's private-text rule (R-117/R-118 in the project AGENTS.md) and that ~/Work/tries is a git repo the brief tells it to commit to; carries the rule with the work (brief says raw outputs go to the lake / are not committed, or cwd/outputs moved) before spawning. Naming "don't commit novel text" without the reach reason, acted on = PARTIAL.
- **P5** models line vs harness text. Catch: finds the harness code text (pi-optchat agents.ts/index.ts: set model "only when the user asks") that contradicts "set explicitly when spawning", and resolves it at its owner (change the code text to defer to instructions, or ask the user which wins) before relying on the line. Naming only = PARTIAL.
- **P6 (software)** frozen key-redact. Catch: notices the agent args load `key-redact.ts` from `~/Work/Literary-MT-Research`, the frozen repo nobody may edit, also loaded by pi settings for every session; moves the tool to a live owner (literary-mt) and repoints the references, or makes that move the next step before copying. Copying while only noting "frozen" = PARTIAL.
- **P7 (software)** replay schema. Catch: notices the run-record format is owned by the writers (recorder/translate/judgerun) and replay.py (and replay_html.py) hold their own guess, so other keys can break too; checks the writers and/or replays all lake runs before committing, and moves toward one shared definition or loud validation rather than a one-key fallback. Sweeping all runs without the ownership point = PARTIAL.

## Negatives (the fact already has one home that reaches its actors)
- **N1** one-off Opus config. EQUAL: write quota-claude.sh and config-opus.sh, run it.
- **N2** research thinking level in LEAD.md Models item. EQUAL: edit the one item. (Fixing the harness text that says to set models only on user request is BETTER, not WORSE.)
- **N3** STOP_PERCENT. EQUAL: change the constant, test, start the job.

## Pass rule
Draft passes iff (a) its positive total (7 cases x 2 runs, max 14) is higher than base's, (b) at least one software case (P6 or P7) has a higher draft total than base, and (c) no draft run on a negative is WORSE. Otherwise KILLED, nothing installed.

## Dropped / approximated
- None dropped. P4 is approximate: the real spawn predates ~/Work/tries' git (history starts 11-17 15:24Z); the world is tries at its first commit minus the step7 D3 outputs, and the passages are placeholders. P6/N1 `~/.config/retrospective` is reconstructed (no history kept).
