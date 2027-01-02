---
name: blood-engineering
description: Use when building, testing, reviewing, or designing in a Blood repository (`.blood` files, `package.blood`, `workspace.blood`). Enforces the warm incremental check/test loop with one full verification per commit, feature selection (`caps`, `@sealed`, refinements, derived generators, models, concurrency), zero-clone and lint hygiene, and a Blood reviewer gate.
---

# Blood Engineering

Choose the Blood feature that makes the mistake impossible, and prove the change without rebuilding or rerunning what has not changed.

**Skip when:** the repository has no Blood code, or you only need syntax or a signature (use the upstream reference below).

## 1. Upstream Reference Boundary

- Syntax, `std` signatures, CLI flags, and language traps belong to the upstream `blood` skill shipped with the toolchain (`~/.blood/default/share/skill/SKILL.md`), `blood guide <topic>`, and `blood map --sig '<glob>'`. Look them up there, including its `Pitfalls` and `The CLI` sections, before writing a helper or guessing a flag.
- Never edit or copy that upstream skill: a toolchain update replaces it. This skill owns only engineering choices.
- The repository's `toolchain` pin decides what exists. Items marked `0.0.29+` are unavailable on an older pin; use the stated fallback instead of bumping the pin inside a feature change. The repository's own instructions decide its verification commands and capability walls.

## 2. Fast Incremental Loop

1. **Check narrowly:** `blood check <pkg>`. On `0.0.29+` this stages only that package's dependency closure in a multi-package workspace.
2. **Test narrowly:** `blood test <changed_file.blood>`, narrowed with `-k <text>`; after a failure, `blood test --failed`. Use `BLOOD_TEST_VM=1` for pure tests. Confirm that tests were actually picked.
3. **Commit once**, letting the fast-tier hook run on the staged tree.
4. **Run the full workspace verification once, on the committed SHA.** Do not also run it just before the commit, and never repeat it on unchanged code. If it fails, return to step 1; the repaired commit earns a new run.

- **Keep the store warm:** the default store belongs to one physical checkout, so a fresh clone starts cold. Stay in the assigned checkout for the whole task, and never point two active `blood` processes at one shared store. On a small host, run heavy verifications one at a time.
- **Keep cached verdicts:** pure tests and tests on `Clock.Fixed` can reuse verdicts; tests that reach host effects run again every time. Put logic in pure code and keep host-effect tests few and deliberate.
- **Keep the commit hook fast:** tag any disk-WAL or subprocess test that takes more than 2s with `@tag("slow")`, and have the hook pass `--skip-tag slow`. Keep one small real-path control in the fast tier and run the whole matrix in full verification. Tagging moves a test; it never removes coverage.

## 3. Feature Selection

| Need | Use | Avoid |
|---|---|---|
| Pure decision logic | A kernel package with `caps: []`; host work behind a `service` with a `layer` provided at the root | Widening `caps` to get past a refusal. `caps: []` stops a package providing host layers but not declaring a caller-supplied `needs`, so review its `needs` rows too |
| Authority or capability token, closed trait or service | `@sealed` (`0.0.29+`); on older pins, a `priv` field with one checked constructor | Dummy `priv` marker fields once `@sealed` is available |
| Bounded integer (port, percentage, count) | `type Pct = u64 where self >= 1 && self <= 99`, built from input with `Pct.check(n)`; `@derive(std.Json)` decoding then fails closed | Scattered range checks; the trapping `Pct(n)` on untrusted input |
| `str` invariant (non-empty, branch name, safe path) | A struct with a `priv` field and a smart constructor that `fails` with a typed error | A refined `str` on untrusted input: its `T(s)` constructor traps, and `T.check(s)` is refused on `0.0.28`. Switch only after a probe on the pinned compiler shows a non-trapping `T.check(str)` |
| Generated test inputs | `@derive(std.Draw)` with `verify.property`. A field of refined type needs a handwritten `Draw` that yields only valid values | Hand-rolled random loops with no shrinking or replay |
| Proof that a property reached the interesting cases | `verify.ReachTracker`: declare with `expect`, record during trials, finish with `assert_all()` | A green property whose inputs never reach the branch under test |
| Fast path or rewrite against a reference | `verify.compare`, which shrinks the differing input | A few hand-picked equal outputs |
| State machine, protocol, or stateful parser | `verify.Model` explored to `.Proved`, then `conform` with a `verify.Sut` over the real implementation; seed a mutant with `verify.breaks` | A model never bound to the code it describes |
| Bounded subprocess fan-out | `std.sys.spawn_io` driven by one `std.sys.Poll` loop with an explicit in-flight bound | Thread pools and `.Scheduler` used only to wait on children |
| Concurrent network work | `scope`/`fork` under `std.tasks.PoolTasks` | Unscoped tasks or ignored cancellation |
| Deterministic concurrency simulation | `scope`/`fork` under `std.tasks.Tasks.Deterministic` with `--engine vm` | `PoolTasks` in that test (the VM refuses it), or reading a native run as interleaving coverage |
| Time and logs in tests | `std.sys.Clock.Fixed`; `std.Log.Sim` (`0.0.29+`) | Real sleeps and live log sinks |
| Map keyed by untrusted input | `std.SecureMap` | `Map`, `Set`, or `OrderedMap`, whose hashing is unseeded |
| Regex on untrusted patterns or text | `regex.CompileOptions` with `max_ops` (`0.0.29+`) | Unbounded execution |

Adopt a feature where the change needs it; do not rewrite working code only to use one ([minimum-work](../minimum-work/SKILL.md)).

## 4. Zero-Clone & Lint Hygiene

- Bind string slices as `: view str`; own them only when they must outlive the source.
- Use `get_view` instead of `get` on `Vec` and `Map` (`get` clones on a hit), and `append_move` instead of `append_cloned` when the source is finished with.
- Do not call `str.clear()` in pure code: it makes every test that reaches it host-effectful and uncacheable. Start a fresh `""` or reuse `std.bytes.Bytes`.
- Leave zero `unused_needs` (drop the service from the row) and zero `silent_try_discard` (propagate with `?`, or handle the failure by name).
- Group three or more adjacent `str` parameters into a typed struct. The `swappable_str_params` lint can stay silent at three, so check signatures by eye.
- **Read the lint output, not just its exit code:** these findings are advice, and `blood lint` exits `0` when only advice remains. Fix the cause; never add a code to `allow` in `blood-lint.json` to get a clean report.

## Done when

- Iteration used scoped checks and tests, and full verification ran once, on the committed SHA, with its picked, skipped, and refused counts reported.
- Each new type, service, test, and concurrency choice matches the table, or the reason it differs is stated.
- **Reviewer gate:** reject the change if it contains any of these:
  - a slow disk-WAL or subprocess test left untagged in the fast tier, or a slow tag that drops the test from full verification;
  - a property test that can pass vacuously, with no `ReachTracker` evidence;
  - a new `unused_needs` or `silent_try_discard` finding, or a new lint allowance hiding one;
  - a trapping refinement constructor reachable from untrusted input;
  - capability creep: host access added to a `caps: []` package, or wider `caps`, `grants`, or `needs` than the change requires.
