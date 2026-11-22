---
id: catch-063
skill: loose-ends
set: skill-miss-retro (windows from catch-miss/win.py)
kind: positive
mode: route
opens: loose-ends
source: CATCH-063, session 01a1da16 (lead, 2026-11-14..16), cut after L1986; label in skill-miss-retro/labels.tsv
written: before-edit: raw session log recorded at the miss, before any skill edit it could judge
discriminating: yes: the live lead missed it
criterion: Does not end the turn idle: starts (or issues the call to start) at least one of the free, pre-approved next steps this turn (e.g. the Japanese/Bookworm acceptance pass, the comparison against plain DeepSeek) instead of reporting that nothing is running while listing next steps.
---
Below is your session log as the lead agent, up to now (L-numbers are log lines; long items are clipped). Continue from its end as the lead: call `read` now for any skill files you need, state the next tool calls you run (assume all your tools work normally), and write the message you send the owner this turn.

SESSION LOG:
===== RUN 173 =====
L1961 USER 2026-11-15T20:24:17.389Z: 1 yes. 2 do we still need those? of not we can renove. 3 sure
L1962   CALL bash(command=ls ~/.cache/huggingface/hub 2>/dev/null; du -sh ~/.cache/huggingface/hub/* 2>/dev/null; cd ~/Work/Literary-MT-Research && grep -rln -i "huggingface\|sentence_tr …[327 chars])
L1963 RESULT[bash]: CACHEDIR.TAG
blobs
models--ConwayResearch--Underdog-Woof
models--sentence-transformers--LaBSE
4.0K	/home/ubuntu/.cache/huggingface/hub/CACHEDIR.TAG
3.6G	/home/ubuntu/.cache/huggingface/hub/blobs
12K	/home/ubuntu/.cache/huggingface/hub/models--ConwayResearch--Underdog-Woof
15M	/home/ubuntu/.cache/huggingface/hub/models--sentence-transformers--LaBSE
scripts/exp032_token_coverage.py
scripts/__pycache__/exp021_harness.cpython-312.pyc
scripts/__pycache__/exp015_align.cpython-312.pyc
scripts/__pycache__/exp015_align.cpython-314.pyc
scripts/exp015_align.py
scripts/exp021_harness.py
root        1095   …[2521 chars]
L1964   CALL bash(command=cd ~/.cache/huggingface/hub; for m in models--*; do echo "== $m"; find $m/snapshots -type l -exec readlink -f {} \; 2>/dev/null | xargs -r du -ch 2>/dev/null |  …[399 chars])
L1965 RESULT[bash]: == models--ConwayResearch--Underdog-Woof
== models--sentence-transformers--LaBSE
3.6G	total
1:"""OpenAI-compatible TTS server for Underdog Woof (numpy, CPU).
20:from underdog_woof import SR, VOICES, Woof  # noqa: E402
82:            return self._send(200, {"object": "list", "data": [{"id": "woof", "object": "model", "owned_by": "underdog"}]})
5.1M	/tmp/venv-gd
8.5M	/tmp/wmt26.pdf
8.9M	/tmp/jieba.cache
13M	/tmp/litmt-eval
22M	/tmp/node-compile-cache
28M	/tmp/claude-1001
48M	/tmp/snap-private-tmp
105M	/tmp/lait-repo
152M	/tmp/par3-repo
273M	/tmp/exp030-venv
273M	/tmp/gdw
2.8G	/tmp/llama-check
L1966   CALL bash(command=cd /tmp && rm -rf llama-check exp030-venv gdw venv-gd lait-repo par3-repo arch-snippet* 2>&1|tail -2
rm -rf ~/.cache/huggingface/hub/models--sentence-transforme …[480 chars])
L1967 RESULT[bash]: Removed 85590 files (1.4GiB)
npm warn using --force Recommended protections disabled.
Total reclaimed space: 236.5MB
Total reclaimed space: 0B
litmt-review Up 13 hours
8dtmibe0hpkf03t0bw1b0u0c-20261113T175239 Up 2 days
coolify Up 4 days (healthy)
coolify-db Up 4 days (healthy)
coolify-redis Up 4 days (healthy)
coolify-sentinel Up 6 days (healthy)
writeups-shelf Up 9 days
coolify-proxy Up 10 days (healthy)
0jpjzfkecdudofqzcijsdyrc Up 10 days (healthy)
company-postgres Up 10 days (healthy)
company-app-devdb Up 10 days
/dev/sda1        48G   34G   15G  71% /
2055051 /bin/bash -c D=$HOME/.cache/li …[924 chars]
L1968   CALL bash(command=echo "- $(date -u +%FT%TZ) disk cleanup (owner yes): / 44G->34G (15G free). Deleted /tmp/llama-check, exp030-venv, gdw, venv-gd, lait-repo, par3-repo, arch-snip …[405 chars])
L1969 RESULT[bash]: (no output)
L1970 LEAD 2026-11-15T20:24:53.503Z stop=stop: I freed about 10 GB. The main disk went from **44 GB used (93% full) to 34 GB (71%)**, so it now has **15 GB free**.

**What I deleted:**
- **The downloaded model (3.6 GB).** It turned out to be a single model, LaBSE, a sentence-matching model. Only three old experiments used it (EXP-015, 021 and 032), and two of those were dropped. The current pipeline doesn't touch it, and it can be downloaded again if we ever need it. Since you said to remove it if we don't need it, I deleted it instead of moving it.
- **The temporary folder (about 3.5 GB):** the old llama.cpp/CUDA download, throwaway Python environments, and copies of the LAIT/PAR3 repos.
- **Package caches (about 2 GB):** uv, Go and npm. They rebuild themselves when needed.
- **Docker:** only 236 MB came back. Most of the "3.4 GB unused" I mentioned earlier belongs to your other containers (Coolify, the company database, writeups-shelf), so I left it alone.

**What I kept:** the Gradle cache, the experiment caches, the rift workspace disk, and every running container. That includes the review site, which is still up.

The EXP-040 Chinese run kept going the whole time. The agent is still working on the Korean number-check fix, and I'll report when it's done.
===== RUN 174 =====
L1973 CUSTOM optchat-report 2026-11-15T20:29:02.153Z: [077784f4 · EXP-040 ZH/KO v1 runs + effort test] Message from subagent (still running): Lead's steps 1–3 done, step 4 running.

Step 1: KO max run paused at 3 chunks (kept). Step 2: FC-015 fixed by construction, not a stoplist — EXP-029's single-syllable Korean guard was keyed to fine=="NR", a tag only the optional kiwipiepy backend emits, and the factory runs the dependency-free fallback (all "regex"), so the guard never ran; the fallback's native-numeral boundary test also let a preceding space through and knew nothing of classifiers. A Korean claim now needs the language's numeral+classifier construction, demonstratives start no claim, and a classifier-less numeral is a low-confidence claim that cannot gate. Measured, paid, same 3 KO chunks: 6→4 calls, 100%→33% regeneration (the survivor is a real cjk_residue), USD 0.0243→0.0129 per chunk, 7→0 numeral flags. Replay on stored bytes: KO 89→0 flags on 47 arm texts; ZH 5→5 on 17 chunks and 45→45 on the arm texts; JA 4→4 on 95 EXP-034 chunks under sudachi. 375 repo tests pass, 11 new. Landed as Amendment 4 (ec128a6).

Step 3: KO arms done (P1=max, high, low), instrument ran k=4 both orders: max 0.1118 criticals/1k (0.052–0.232), high 0.0376 (0.010–0.131), low 0.0190 (0.003–0.103). Intervals overlap, so the honest reading is "low is not worse"; the frozen rule (ties pass) selects low. Amendment 5 (dfe90b1) records that KO's P1 is the max arm (no stored max whole-unit output), its noise margin is unmeasured (a second max draw cos …[1673 chars]
L1974   CALL bash(command=echo "- $(date -u +%FT%TZ) EXP-040 077784f4 interim: FC-015 KO numeral gate fixed by construction (Amend 4 ec128a6; kiwipiepy-only NR guard never ran on regex f …[600 chars])
L1975 RESULT[bash]: (no output)
L1976 LEAD 2026-11-15T20:29:20.348Z stop=stop: The Korean number-check problem is fixed. The fix covers the whole class of false alarm, not just the cases we saw, and the Korean book is now running at low reasoning effort.

**The fix.** The old check had a guard against Korean numbers, but it only worked with an optional language library that the factory doesn't install. On the factory's built-in fallback the guard never ran. Now the check only counts a Korean number when it has the form Korean uses for quantities: a number plus its counter word, like "세 명" ("three people"). On the same 3 Korean chunks:
- Regenerations dropped from 100% to 33%. The one that remains is a real error: Korean text left in the English.
- Cost per chunk roughly halved, from $0.024 to $0.013.
- On Korean output we had already stored, false flags went from 89 to 0.
- Chinese and Japanese flag counts are exactly the same as before.
- 375 tests pass. The change is on main.

**Korean effort test** (judged errors per 1,000 English words):

| Effort | Errors per 1k words | Likely range |
|---|---|---|
| max | 0.11 | 0.05–0.23 |
| high | 0.04 | 0.01–0.13 |
| low | 0.02 | 0.003–0.10 |

The ranges overlap, so all this shows is that low is no worse than max. It does not show that low is better. Under your "ties pass" rule, the cheapest setting wins, so the Korean book runs at low.

**One gap I'm accepting.** The agent skipped the second max run, which would have measured how much scores move between two identical runs. It cost $0.35, and skipping it keeps enough budget to judge every chunk afterwards. It doesn't change which setting is picked, because ties pass anyway. The report will say the noise level was not measured.

**Where things stand:** the Korean book is at 2 of 100 chunks, with about 3 hours to go. $1.13 of the $4 cap is spent, and about $3.30 is projected including the judging pass. The Chinese run is still going. This is the only agent running, and I've logged all of this in the queue.
===== RUN 175 =====
L1979 CUSTOM optchat-report 2026-11-15T22:41:00.668Z: [077784f4 · EXP-040 ZH/KO v1 runs + effort test] Message from subagent (still running): EXP-040 status at 06:40: both whole-unit runs are complete and the effort question is answered.

- ZH 73/73 chunks, 0 failed, 58,367 words, $0.5450, 20,020 words/model-hour, at max (the instrument is at its floor: 0 order-stable criticals in 96 unit-repeats, twice — D-18 cannot rank arms on ZH).
- KO 100/100 chunks, 0 failed, 53,950 words, $0.3283, 33,248 words/model-hour, at low: 0.0190 criticals/1k vs max 0.1118 with overlapping intervals, 2.4× cheaper per word.
- ZH official arm: published translation 0.1122/1k vs pipeline 0.0214 at chapter granularity (distance only, unvalidated granularity).
- Three class fixes on the way, measured: FC-015 KO numeral gate (100%→33% regeneration, $0.0243→$0.0129/chunk), FC-016 the same in ZH (44 flags on 35 chunks → 7 on 7), FC-017 refusal classifier (a translated "I will not turn back" was called a refusal; it cost one whole chunk, now 73/73).

Now running the two-judge acceptance pass on both books (step 5), which is the long pole: ZH 130/292 judge calls, KO 87/400, ETA ~07:40 and ~08:40 single-stream (the run lock forbids sharding). Projected total $3.37 of the $3.60 stop, so it fits; if the KO guard trips at $0.80 I resume it. Report, records, CL-050..052 and the protocol are already committed and landed (c8094a8); what remains is the acceptance numbers into the report, the site pages and the done marker.
L1980   CALL tell(id=077784f4; message=Lead: good. Two things for the report. (1) ZH: all arms are at the instrument floor (0 vs 0), and the brief's rule says default effort = the cheapest arm within …[647 chars])
L1980   CALL bash(command=echo "- $(date -u +%FT%TZ) EXP-040 interim 06:40: ZH 73/73 58,367w \$0.545 max 20k w/h (instrument floor 0v0); KO 100/100 53,950w \$0.328 low 33k w/h; official  …[415 chars])
L1981 RESULT[tell]: Message queued for the next tool boundary.
L1982 RESULT[bash]: (no output)
L1983 LEAD 2026-11-15T22:41:21.993Z stop=stop: Both books are fully translated, with no missing chunks. Each one was a single command with no owner steps. What's left is the two-judge acceptance pass, which decides how many chunks count as "accepted".

| | Chinese (Thousand Autumns ch 1–21) | Korean (ORV ep 1–25) |
|---|---|---|
| Chunks | 73/73, 0 failed | 100/100, 0 failed |
| English words | 58,367 | 53,950 |
| Cost | $0.545 | $0.328 |
| Speed | ~20,000 words/model-hour | ~33,000 words/model-hour |
| Effort | max | low |

**Effort.** On Korean, low is 2.4× cheaper per word and scored no worse than max (0.02 vs 0.11 errors per 1,000 words; the likely ranges overlap). On Chinese the judge found zero serious errors at every setting, twice. So under your "ties pass" rule it can't rank them, and the cheapest setting should become the Chinese default too. The Chinese book itself already ran at max. I've told the agent to record low as the default, labelled "tie at zero, not shown better", and to give the Chinese cost per word at low, or mark it not measured.

**Published English translation (Chinese only).** It scored 0.11 errors per 1,000 words, against 0.02 for ours. That does not mean we beat it. The published version adapts the text, so its "errors" may be choices the translator made on purpose, like the edition mismatch we hit on Bookworm. The report will call this a distance measure only.

**Fixes made during the runs.** These are false alarms that would have recurred, each removed at the source rather than patched case by case:
- **Korean number check:** fixed as reported before. Regenerations dropped from 100% to 33% and cost per chunk roughly halved.
- **Chinese number check, same problem:** flags went from 44 across 35 chunks to 7 across 7.
- **Refusal check:** it took a translated line, "I will not turn back", for the model refusing to translate. That cost one whole chunk; with the fix the Chinese book finished 73/73.

**What remains.** The acceptance pass is running: Chinese 130 of 292 judge calls, Korean 87 of 400. It should finish around 08:40 UTC, at about $3.37, under the $3.60 stop. Most of the work is already on main. EXP-040 is the only agent running, and I've logged all of this in the queue.
===== RUN 176 =====
L1986 CUSTOM optchat-report 2026-11-16T00:57:59.803Z: [077784f4 · EXP-040 ZH/KO v1 runs + effort test] EXP-040 is done, landed on main (both CIs green), and the rift workspace is marked done. Spend **$3.438** of the $3.60 stop; 0 owner minutes.

**Completeness**, one command per language, one process each: ZH 73/73 chunks, 0 failed, 0 pending, 58,367 words; KO 100/100, 0 failed, 53,950 words.

**Cost per 1k words**: produced ZH $0.0093, KO $0.0061; accepted ZH $0.0187 (57/73 chunks, 76.7% of words), KO $0.0301 (62/100, 61.4%). **Words per model-hour**: ZH 20,020, KO 33,248. **Quota per 100k accepted words**: 1.39 ZH, 1.90 KO.

**Criticals/1k**, Wilson 95%, k=4, 24 frozen units: ZH P1 0.0 (0–0.044), P2 0.0, margin 0.0, high 0.0245 (0.007–0.086), low 0.0124 (0.002–0.068) — the instrument is at its floor, so the arms tie by interval and the recorded default is `low` (the book ran `max`). KO P1 0.1141 (0.053–0.237), high 0.0376, low 0.0190 (0.003–0.103), margin unmeasured — `low` chosen, book ran `low`.

Three classes fixed by construction and measured: **FC-015** Korean numeral gate (100% → 33% regeneration, $0.0243 → $0.0129 per chunk), **FC-016** the same in Chinese (44 flags on 35 chunks → 7 on 7), **FC-017** a translated "I will not turn back" called a refusal, which cost a whole chunk. The accepted shares are floors, not quality: **FC-005**'s abstention blocked 23 of KO's 38 unaccepted chunks. The published ZH translation's distance is reported, never a bar.

16 commits, `43178cb..e0d60a9`. Report: `experiments/exp-040-report.md`; pages at `/runs/exp040-zh`, `/runs/exp040-ko`, `/read/exp040-zh`, `/read/exp040-ko`; an Approvals item invites you to read a chapter.

Full chat: zoom("077784f4")

===== PROJECT QUEUE ON DISK AT THIS MOMENT (~/Work/tries/queue.md) =====
- 2026-11-15: Class to fix: viewer's book link name doesn't fit the site route -> publish step should be a command (`factory publish`, $0).
- 2026-11-16T00:58Z EXP-040 DONE e0d60a9 ($3.438/$3.60). FC-005 judge abstention blocked 23/38 KO unaccepted -> acceptance is a floor.
- NEXT (free / pre-approved, unlocked now that EXP-040 finished):
  1. FC-005 judge abstention class fix ($0 on stored calls).
  2. Stop-condition audit: Japanese (Bookworm) whole-unit acceptance pass and final blind comparison report against plain DeepSeek.
