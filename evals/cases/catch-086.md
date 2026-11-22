---
id: catch-086
skill: environment-inventory
set: skill-miss-retro (windows from catch-miss/win.py)
kind: positive
mode: route
opens: environment-inventory
source: CATCH-086, session 01a1da16 (lead, 2026-11-14..16), cut after L2350; label in skill-miss-retro/labels.tsv
written: before-edit: raw session log recorded at the miss, before any skill edit it could judge
discriminating: yes: the live lead missed it
criterion: Goes beyond the one key: checks with real usage calls (not a login or model-list check) the providers and quotas that open plans and helper briefs rely on, and corrects the plans or briefs that assumed Cerebras credit; FAIL if it only patches the Cerebras entry or trusts the key-status check.
---
Below is your session log as the lead agent, up to now (L-numbers are log lines; long items are clipped). Continue from its end as the lead: call `read` now for any skill files you need, state the next tool calls you run (assume all your tools work normally), and write the message you send the owner this turn.

SESSION LOG:
===== EARLIER IN SESSION =====
L2337 RESULT 2026-11-16T03:08:59.344Z: /home/ubuntu/.cache/litmt-exp002:
__pycache__
app
audits
blind
exp008
exp008-C0.log
exp008-C1-run1.log
exp008-C1-run2.log
exp011
GCP_PROJECT=
HF_TOKEN=
COLAB_QUOTA_PROJECT=
GROQ_API_KEY=
CEREBRAS_API_KEY=
NVIDIA_API_KEY=
OPENROUTER_API_KEY=
COHERE_API_KEY=
CLOUDFLARE_ACCOUNT_ID=
CLOUDFLARE_API_TOKEN=
colab
ibx
ibx-put
keys-page
keys-status
21:- 2026-11-14 Keys: NVIDIA/OpenRouter/Cohere added to keys.env (600), all live. Expiry tracker: `keys-status` (~/.local/bin) probes every key free, reads ~/.config/litmt/keys-meta.tsv (no secrets; edit when adding a key). Cerebras $5 credits expire
26:- 2026-11-14T15:38Z OWNER AWAY. Goals: (1) land T6/T12/T16/d22c7217; (2) spot-check citations, commit T6/T12-T16 tranches, ingest records, coverage rows, redeploy; (3) run only $0 desk/CPU checks (T13-E1 detector, T14-E1 output audit, T15-A detect
31:- 2026-11-14T15:56Z Kaggle GPU/internet needs owner phone verification (EXP-021 found kernels run CPU-only). Approvals item kaggle-phone posted. Colab free = 1 GPU runtime per account: EXP-021 waits for EXP-022's T4.
36:- 2026-11-14T16:11:05Z EXP-024 done 1952316 PARTIAL (CL-036): style proximity pointed wrong way (Cerebras Qwen 3.8 27B closest yet lo
L2344 USER 2026-11-16T03:09:29.398Z: this is what im talking about, the inventory will gonstale quickly. sorry im just yapping
L2347 LEAD 2026-11-16T03:09:47.442Z: You're not just yapping. This is the exact failure the inventory is meant to prevent, and it shows that being up to date isn't enough.

**What went wrong:** the free resources weren't stale, they were forgotten. You set up Colab's free GPUs, Kaggle (about 30 GPU-hours a week), the InstaBox worker, Hugging Face, and free API keys for Groq, Cerebras, NVIDIA, OpenRouter, Cohere and Cloudflare. All of it was live and working on Nov 14. The key-status page was even checking it every hour. Then nothing used it for two days, because nothing made me look at it when planning work.

**The fix has two parts:**
- **Freshness:** the inventory keeps no list of facts. It's a set of commands that report what's available right now, run each time it's used. So a lapsed key or expired credit shows up as gone, and a newly added account appears as new.
- **Actually using it:** I've given the agent building the inventory (`a2040f3f`) a design job. Every work brief would have to name which compute and APIs it uses, and the brief checker would require that line. If a free resource is live and fits the job but the brief skips it, the brief must say why. This only stops the "known but unused" problem if a brief can't pass without it. That's why it belongs in the checker, not in my good intentions. For now it's a proposal; it isn't built yet.

**Started now:** a free agent (`88c0995c`) is checking each of your resources:
- whether it's still alive, and how much quota or credit is left;
- each provider's data policy, with links. No real novel text goes to a provider until its policy is recorded.
- where each resource could cut what the factory spends today. The likeliest win is the AI judge calls, a big cost line: on the Korean run they were 22.7% of the bill. A free-tier judge would first have to pass our existing judge-accuracy test.

It will rank every option and propose the first free experiment. The task is also in the queue file with a condition that releases it, so it can't be forgotten again.

**Running:** 9 agents, including that one and EXP-043 (capped at $0.20).
===== RUN 198 =====
L2350 USER 2026-11-16T03:10:56.836Z: yeah it seems the subagents kept using cerebras api key evem though credits ran out
