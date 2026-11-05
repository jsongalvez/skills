# Ideas inbox

Untried perf ideas. Add one entry per idea with the template below, newest first. When an idea is tried, update its status. A win moves into the SKILL.md Techniques table, with its numbers in evidence.md.

```
## <short name>
- Source: <link or who said it, date>
- Claim: <what it says, in one or two sentences>
- Mantra: <don't do it | don't do it again | do it less | do it later | do it concurrently | do it cheaper | do it when nobody is looking>
- Test here: <the measurement that would prove or kill it>
- Status: untried | tried, won (<commit>) | tried, lost (<number>)
```

## Command timing hooks for agents
- Source: @thomasboser on X, Nov 2026.
- Claim: hooks that time each shell command the agent runs show slow builds and test loops that agents repeat without noticing.
- Mantra: don't do it again.
- Test here: count commands of 60s+ repeated in one turn before and after the agent sees the timing note.
- Status: tried, partly. opt-chat now runs `~/.opt-chat/hooks/cmd-timing.py` on every call (fork 24fd447). It notes runs of 10s+ and warns after three 60s+ runs in 30 minutes. Its effect on repeat runs is unmeasured.

## Data-oriented design ("caching is cope")
- Source: a perf post shared Nov 4, 2026.
- Claim: lay data out for the access pattern (flat arrays, one pass) instead of adding caches over slow structures.
- Mantra: do it cheaper.
- Test here: profile per-row work in list screens; ask before removing any cache.
- Status: tried, partly won. The client-side one-pass fix gave ~8% (32af9915). The backend was not code-bound (D1).

## Holding many idle connections is cheap
- Source: the twelve-dollar-server challenge, 280,000 concurrent users for 5 minutes on a small server. Shared Nov 4, 2026.
- Claim: one small box holds a huge number of mostly idle connections when nothing per connection allocates much.
- Mantra: do it cheaper.
- Test here: concurrency load test with idle-heavy users; watch memory per connection and pool waits. Weigh against our 90s proxy idle timeout.
- Status: studied. The study found the 280k held but the users were mostly idle (inferred). Nothing applied beyond fewer SQL statements per request.

## Wide events instead of metrics
- Source: a Datadog/OpenTelemetry post shared Nov 4, 2026.
- Claim: one wide event per request with every field you might filter on beats separate metrics, logs and traces.
- Mantra: do it less (fewer systems to query).
- Test here: can one query over the span table answer "why was this request slow"?
- Status: tried, won. Spans go into our own Postgres, one wide event per request, with `traceparent` from the web app (5196839b, c4a32414).

## Per-route CPU instead of wall time on shared boxes
- Source: our Oct 27 profile run.
- Claim: on a busy shared machine, CPU ms per request stays stable while wall latency swings 2x.
- Mantra: none; this is about the instrument.
- Test here: add CPU ms per request to `route-bench` output.
- Status: untried as a tool.
