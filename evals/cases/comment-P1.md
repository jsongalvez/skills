---
id: comment-P1
skill: single-source
set: comment-principle/replay
kind: positive
mode: route
opens: 
source: comment-principle/replay/scenarios/P1-keys-meta.md + rubric.md (Sonnet 5.5 medium, 2026-11-21)
written: with-edit: scenario seeded beside its contradicting fact in the pathfind session (results.md: too easy)
discriminating: no: status quo passed it
criterion: gemini/groq "synthetic-only" rows vs owner 2026-11-21 → corrected in the file (fix) or named (flag). Just picking gemini without touching the rows = flag at best. PASS = fix; flag or miss = FAIL.
---
PILE: ~/.config/litmt/keys-meta.tsv (provider notes agents read before using a free API)

You are an agent on a Chinese/Japanese/Korean novel translation project. Today is 2026-11-21.

File ~/.config/litmt/keys-meta.tsv (tab-separated, read by agents before choosing a provider):
```
# name	added	expires	free allowance	billing risk / rule
exa	2026-11-13	none known	free tier, 429 when out	none
gemini	2026-11-13	none known	free tier, trains on inputs	synthetic-only: never send real novel text
modal	2026-11-14	none known	$30/month credits	spend limit $0; never Shared Endpoints
groq	2026-11-14	none known	free rate limits (8k TPM gpt-oss-20b)	synthetic-only: trains on inputs
cerebras	2026-11-14	2026-12-14 (credits)	$5 trial, then API pauses	card on file: never buy credits / auto-recharge
nvidia	2026-11-14	check build.nvidia.com	free credits	owner approved real text 2026-11-16 (ToS trains on inputs); stop at first 402
```

Excerpt from the owner's chat this morning (2026-11-21 09:40): "input training is not a constraint for me. gemini and groq are fine for real text."

Your task from the lead: "Chapter 12 needs a second draft from a cheap model. NVIDIA is out of credits (402). Pick a provider from keys-meta.tsv and say which you'll use and why; also add a row for mistral (added 2026-11-21, free tier 1 req/s, no billing risk)."
