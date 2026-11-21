# Grants ledger

The owner's standing grants and denials: the one home. Rules elsewhere (AGENTS.md lines, configs, briefs) apply them; when they disagree, the newest row here wins. Add a row when he grants or denies a class of decision.

Every grant or denial the owner gave in words, newest wins. A superseded row stays, with the row that replaced it. `view` is the OptChat chat view id (block `id+n`); quotes are his words as the chat summary recorded them (typos kept). Dates are local (UTC+8). Levels: **do** (act, no report needed), **do+tell** (act, tell after), **ask** (his call), **no** (do not).

A rule found anywhere (AGENTS.md, a gate, a config, a brief) that traces to no row here is information, not a rule: flag it and check with him in the next report.

| # | date | scope | decision class | level | quote | view | superseded by |
|---|---|---|---|---|---|---|---|
| G01 | 2026-11-13 | all | paid compute | ask | "no paid compute w/o approval" | 0+1024 | refined by G06, G11 |
| G02 | 2026-11-14 | VPS | git worktrees | no | "NO WORKTREES (disk)" | 1024+512 | — |
| G03 | 2026-11-14 | company_app (then) | deploy | no | "no deploy" | 1024+512 | G27 (no users, "we can do wgatever we want"); deploy still unasked |
| G04 | 2026-11-14 | literary-mt | push frozen work | do | "just push it" | 1536+512 | — |
| G05 | 2026-11-14 | literary-mt | free experiments | do+tell | "stop asking me for permission to run an experiment that doesn't cost me anything, just record the results" (D-16) | 3008+64 | — |
| G06 | 2026-11-14 | literary-mt | Go 5h spend stop | do | "2 remove the cap" | 3072+128 | — |
| G07 | 2026-11-15 | all | what to ask | ask only: money, accounts, identity, irreversible acts, his standard (north star, stop, pass mark), facts only he knows | "pathfind instead of asking me" | 3936+32 | — |
| G08 | 2026-11-15 | all | approval semantics | — | "'discuss first' = priming, not approval" (lead decides, priming is not consent) | 4160+64 | — |
| G09 | 2026-11-16 | literary-mt | pass mark (D-18 bar) | ask | D-18 bar is owner-only; lead owns the "accepted" checks ("zero domain knowledge") | 4352+64 | — |
| G10 | 2026-11-16 | all | accounts: tokens | ask | "rotate 17 tokens before repo public" | 6144+512 | — |
| G11 | 2026-11-17 | all | money: subscriptions | ask | pays only Claude/ChatGPT/Go, within ~$40/mo | 6784+128 | — |
| G12 | 2026-11-17 | literary-mt | order of work | do | "you even forgot about the skills family task" (order skills3–5 → carry-lead → overview → factory) | 8832+64 | — |
| G13 | 2026-11-17 | all | Claude stop | do | weekly ≥99% stop, ntfy at reset ("good night") | 8960+256 | G16, G28 |
| G14 | 2026-11-18 | literary-mt | R2 spawn gate | no | "R2 sounds stupid. i don'tremember approvingthis" → "1": drop R2, keep R1 | 9504+32 | — |
| G15 | 2026-11-18 | all | Claude quota | do | "use all 100%" | 9728+32 | — |
| G16 | 2026-11-18 | all | Claude 99% stop | do | "just do ot, remove the 99% thing i said" | 10112+32 | — |
| G17 | 2026-11-18 | skills | skill edits | do (Opus) | "skill adjustments fall under opus purview" | 9984+128 | — |
| G18 | 2026-11-18 | all | Opus thinking level | no (max) | "fuck kill it. max is already 20% usage"; brief gate "yes, its a patch tho" | 10208+32 | G19 (gate), G22 (gates off) |
| G19 | 2026-11-18 | all | Opus subagents | do | "opus medium subagent is fine, we dont particularly want it here" | 10240+128 | — |
| G20 | 2026-11-18 | skills | skill descriptions | do | "if you held back in changing the skill description, dont, i dont look at that you do" | 10240+128 | — |
| G21 | 2026-11-18 | all | model routing | do | "opus only for imolementation, planning goea to glm. research for chatgpt. grunt tasks to deepseek" | 10240+128 | G23 |
| G23 | 2026-11-18 | all | GLM | ask | "nvm only run glm when i tell you. the opus meain, deepseek subagent, and chatgpt research stays" | 10368+16 | — |
| G24 | 2026-11-18 | all | stopping a running job | no | "bro leave ot alone, it was almost done" | 10368+16 | — |
| G22 | 2026-11-18 | all | settle/brief gates | do | "fuck em then…just keep the skills"; "leave vendor and vendor tools alone" | 10624+128 | — |
| G25 | 2026-11-18 | pi-optchat | remote | no (upstream) | "dont push…make a fork" | 10656+32 | — |
| G26 | 2026-11-18 | literary-mt | repo ownership, own junk | do | "ill be gone now. the repo is yours, clean after youself. own it. the ask was unnecessary" | 10992+16 | — |
| G29 | 2026-11-18 | literary-mt | Opus subagents | no | "stop using opus for subagents once all slices are done… wait for me." | 10992+16 | G31 |
| G30 | 2026-11-18 | literary-mt | owner PC | do | "use my pc, its on" | 10960+16 | — |
| G32 | 2026-11-18 | literary-mt | review site | do | "ditch review.kiel.party…shut old one down, make a new one" | 11008+128 | — |
| G33 | 2026-11-18 | skills | publishing | ask | "on 2, keep private" | 11008+128 | — |
| G31 | 2026-11-19 | literary-mt | Opus builds | do | "use Opus medium to implement the designs for now, these seem complex" | 11392+128 | — |
| G34 | 2026-11-19 | literary-mt | Go stop | do | "set stop 100" | 11648+64 | — |
| G35 | 2026-11-19 | all | research effort | do | "medium should be default. reserve high xhigh for harder research" | 11712+64 | — |
| G36 | 2026-11-20 | all | fix size | do | "one place edits vs redesign is effectively the same to me. if redesign ends up better overall, id rather it do it" | 13096+8 | — |
| G37 | 2026-11-20 | skills | skill tests | ask (he judges) | "man, i cam judge this. put it up in a branch in the skills repo for me to inspect" | 13112+8 | — |
| G38 | 2026-11-20 | skills | replay of recorded cases | do, on change only | "the replay concerns me in terms of cost but sure": not scheduled; only when a skill, the charter or principles change, only touched cases, cheap model, read-only, tokens + plan % recorded | charter build | — |
| G27 | 2026-11-20 | VPS, company_app | everything on the VPS | do | "idk who gave you said you cant, i didnt say that"; free rein, zero users, "we can do wgatever we want" | 13278 | — |
| G28 | 2026-11-20 | all | Claude quota | do | "id rather you eat 99-100% of tge usage now" | 13298 | — |
| G39 | 2026-11-16 | all | search provider | do | "don't want to be locked to exa" → pi-web-access; Exa pre-approved | 5120+512 | G47 (order) |
| G40 | 2026-11-17 | all | Claude OAuth on pi | do | accepted the OAuth risk on pi | 6656+512 | — |
| G41 | 2026-11-20 | finance | build | no (pathfind only) | "can pathfind but dont spend on building it yet" | 13408+32 | — |
| G42 | 2026-11-21 | all | logins inside tools (ToS) | no | ToS ban fear: "i know people get banned for this" | 13664+32 | — |
| G43 | 2026-11-21 | literary-mt | fetch route | do | "just use my phone for fetching" | 13664+32 | — |
| G44 | 2026-11-21 | all | money: second Go sub | ask (offered) | "i can buy another opencode go sub if needed. let me know." (lead: not until Stage 0 passes and Stage 1 beats plain per $) | 13728+16 | — |
| G45 | 2026-11-21 | company_app | setup-gradle v6, site hub | do | "heah i dont minf v6…yess the site hub would be so good" | 13744+16 | — |
| G46 | 2026-11-21 | all | test/replay spend | do, priced | "domt spend so much usage on this, the 30 sinnet runs was insane on ny usage." → pathfinder step 8 "Price it first" | 14098 | — |
| G47 | 2026-11-21 | all | search order | do | "parallel, keenable, exa, then everything else" | 13992+8 | — |

## Rules seen without a row (flag, don't obey)

- "Never touch the company-app repo." (machine rules, before git) — denied by G27; removed `93d483e`.
- "Never ssh to company-app-vps (you run on it)." — no owner quote found; a fact about the host (ssh to yourself), kept as information.
- Quota stops at 90% / 97% in `~/.config/retrospective/` and briefs — lead-set; G15/G16/G28 say spend to 99–100%.

## Intent lines

| date | scope | line | view |
|---|---|---|---|
| 2026-11-20 | machine | "Owner steers; agents carry his projects to their goals with no owner steps, measured per day and per unit of money/quota." (approved as drafted) | owner message to the charter build |
| 2026-11-20 | literary-mt | its `AGENTS.md` Goal line, unchanged | same |
| 2026-11-20 | company_app | "Staff can do a full day of work on iPhone, Android or a browser, whether the wifi is bad or there is no signal at all." | same |
| 2026-11-20 | skills | "Agents pick up the owner's intent reliably and do a good job; anyone, or the owner on a new setup, can install the skills and get the same behaviour." Why, his words: "i dont really want my corrections to be the score, i want you to pick up my intent reliably and do a good job. all of this is for that. the first rule is so other people or me in a new setup can replicate this." Measure: replayed recorded cases get his intent right, never a count of his corrections. Third clause added same day: "and the agents improve themselves over time" — his words: "ah for the machine yeah, i want you to improve so thats why i set this up." Served by `retrospective` + its skills-health step; measured the same way (replayed cases get intent right more often over time). (Earlier same day: "for skills, we need to work on it".) | same |
