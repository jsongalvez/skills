---
name: perf-playbook
description: "Index of performance techniques that worked before, each with when to use it, how to measure it, the tool, and a real result. Start here for any speed work on an app or service: 'make it faster', 'it feels slow', 'perf sweep', 'what did we do last time', or applying past perf lessons to a new project. Also holds the inbox of untried perf ideas: 'add this tweet/idea to the perf playbook'."
---

# Perf playbook

This skill is an index. The loop itself is the **Perf issue** playbook (`../poteto-mode/playbooks/perf-issue.md`), or **Hillclimb** for a run of attempts. For a web app on phones, the **phone-perf** skill holds the frozen profile, the harnesses and the gates; this index points into it. Each technique below names its instrument. Real results with their commits are in [evidence.md](evidence.md). Untried ideas are in [ideas.md](ideas.md).

## The loop

1. **Measure the felt path first.** Pick the flows a user waits on and time them on a frozen profile (device, network, data size). Count rounds and calls, and split each wait into client time, network and server time. Without this baseline, a change has no before.
2. **Find the limiter.** Apply `../principle-explain-the-number/SKILL.md`. A wait that is 7s on the client and 18ms on the server is a network or connection problem, not a query problem.
3. **Pick a mantra.** Every win in [evidence.md](evidence.md) is one of these. Name it in the decision log row.
   - _Don't do it._ Delete the work: a re-read nobody needs, a log line formatted twice.
   - _Do it, but don't do it again._ Read a fact once per request; answer a write with the new state.
   - _Do it less._ Fewer rounds, fewer statements, fewer rows, narrower columns.
   - _Do it later._ Paint first, prefetch after paint; show the tap's result, sync behind it.
   - _Do it concurrently._ Start independent reads together.
   - _Do it cheaper._ An index, a single pass, a formatter built once.
   - _Do it when nobody is looking._ Prefetch on idle, warm caches after a deploy.
4. **Change one thing, then measure before and after** on the same profile, back to back. Vet the number with `../benchmark-checklist/SKILL.md`. A gap inside the noise band is no win.
5. **Log the attempt** with hypothesis, change, before, after, the guard test that failed before the change, and the verdict. Losers stay in the log. After the deploy, add a production row. A kept change has no production number until that row exists.

Every number you report says whether it was measured, inferred or guessed.

## Techniques

Each entry gives when to use it, what to measure, and the tool. The result column points into [evidence.md](evidence.md).

| Technique | Use when | Measure with | Result |
| --- | --- | --- | --- |
| Find implicit state machines | a screen flashes, shows a spinner over saved data, or a tap feels slow | the **find-state-machines** skill: one table of hand-kept states and the perf bugs in each | [state machines](evidence.md#state-machines) |
| Blank-frame film | a refresh or tap repaints the whole screen | film the reload, count blank frames per build; bisect with the counts before blaming a commit | [refresh](evidence.md#refresh) |
| Rounds per flow | sign-in, open or save feels slow on a phone | the **phone-perf** skill: drive the flow in a real browser with added latency; count calls and dependent rounds | [rounds](evidence.md#rounds) |
| Fold a follow-up into the write | a save is followed by a second request (children, a re-read) | rounds and writes per save | [rounds](evidence.md#rounds) |
| Sequential-await scan | client or server awaits A, then B, where B doesn't need A | read the hot paths for back-to-back awaits; count rounds before and after `Promise.all` or the server-side equivalent | [rounds](evidence.md#rounds) |
| Optimistic write with an outbox | the user waits on the server to see their own tap | time from tap to the row on screen; refused writes must show and retry | [optimistic](evidence.md#optimistic) |
| Perceived-speed states | a refresh is unavoidable | show the saved screen at once, say "Updating..." only past ~300ms, highlight changed values | [refresh](evidence.md#refresh) |
| Main thread per tap | a tap is slow with a warm network | CPU-throttled browser (4x), Event Timing per tap, top self-time functions | [main thread](evidence.md#main-thread) |
| CPU profile / flame graph | server CPU per request is high or unexplained | a sampling profiler on a warm process (JFR, async-profiler, pprof, py-spy), per-route CPU ms, % of samples per library | [server CPU](evidence.md#server-cpu) |
| Statements per request | a route runs many queries or repeats lookups | log every statement with its trace id on a local copy; group by route | [statements](evidence.md#statements) |
| Server time per route | you need a server-only number, free of network and browser | the app's own `Server-Timing` (db and app ms), many requests per route | [statements](evidence.md#statements) |
| Database load test | it's fast now but the data will grow | seed a throwaway database at 1x, 10x, 100x, 1000x; time each route; medians with bootstrap CIs | [load test](evidence.md#load-test) |
| Concurrency load test | many users at once, pool or lock limits suspected | simulated users with think time (k6 or similar); p95 per route and max pool use | [pool](evidence.md#pool) |
| Data-oriented pass | a list screen does per-row work that scales with the list | per-row work inside a loop over the whole list; one pass into a map | [main thread](evidence.md#main-thread) |
| Idle connection stall | the first request after a phone idles takes seconds; the server says milliseconds | compare client wait with server time on the same trace; check proxy idle timeouts against the mobile path | [connections](evidence.md#connections) |
| Production probe and alerts | you need to know when a route gets slow | a timed synthetic flow every few minutes plus p95 from real traffic; alert on two breaches in a row | [probe](evidence.md#probe) |
| Prompt-cache hit rate | an LLM agent's cost or latency per turn is high | cache read vs write tokens per call, the cache's TTL from usage data, the cause of each miss | [LLM cache](evidence.md#llm-cache) |

## Traps we hit

- **Count rounds, not calls.** Batching parallel reads into one request looked 43% faster locally and was noise on the phone profile. Parallel reads over HTTP/2 already share a round.
- **Instruments slow what they measure.** Logging every statement slows each request. Take timings with tracing off.
- **Poll fast.** A harness that waits with a backing-off poll reads hundreds of ms late. Compare it with an in-page `performance.now()` mark.
- **Ask git before calling state a bug.** A cache drop that a scan ranked as the top bug was intended. Find the commit that made it.
- **A shared box lies.** Other load doubles medians. Bench back to back, prefer CPU ms per request over wall time, and rerun on an idle box before trusting a regression.
- **Bisect with the film.** A suspect reverted on belief was not the cause. Count blank frames across builds first.

## Adding to this skill

- **A new idea** (a tweet, a post, a talk) goes in [ideas.md](ideas.md) as one entry: source link, the claim, which mantra it serves, how we would test it here. Leave the status `untried`.
- **A tried idea** moves into the Techniques table when it won, with its result in [evidence.md](evidence.md). A loser stays in ideas.md with status `tried, lost` and the number that said so.
- **A new result** goes in evidence.md under its technique: before, after, profile, commit, and `measured` or `from memory`.
