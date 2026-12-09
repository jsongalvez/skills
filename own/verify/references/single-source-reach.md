# Single-source caller-reach proof

Open when verifying or changing a shared rule, config, pricing/rate table, constant, path, or schema relied on by multiple entrypoints or callers. Single source of truth requires **reach**: proving what every real caller actually loads from its real starting directory.

**Never rely on grep or file counts alone.** Searching one directory (`config/`) misses shadow copies, archive fallbacks, relative-path traps, and `PYTHONPATH` differences.

## 1. Build the caller-reach matrix (before editing)
Enumerate every real entrypoint (systemd unit, cron job, CLI, web server, script, hook) and its **actual production working directory, user/env, and command**.
- Observe **each entrypoint in its actual production working directory** (never only a `/tmp` copy) running the **exact production entrypoint command itself** (e.g., `cd <app-dir> && strace -f -e trace=openat python3 -m <pkg>.api` and `cd <app-dir>/jobs && strace -f -e trace=openat python3 reconcile.py`). Prefer tracing an existing authorized run; otherwise isolate live side effects via stripped live DB/write creds or a scratch DB target while preserving exact real-CWD path resolution (never rely on bare `timeout` to stop a write-capable job, and if neither is safely possible, mark caller reach `unverified`). **Never** substitute `python3 -c "import ..."`, helper calls with hardcoded relative paths, or invented CLI flags like `--dry-run`.
- Opening a file path (`openat`) proves path resolution, not accepted content (a parser can fail and silently fall back). Confirm runtime evidence of the accepted source and loaded value/version as well as the resolved `realpath`.
- Record each hit across the repo (`canonical` / `shadow or archived copy` / `contradicts` / `reference`).

## 2. Pick the canonical home & dismiss shadow homes
- The canonical home lives in the layer that owns the subject and reaches every caller.
- **Dismiss shadow, archived, frozen, scratch, or CWD-only paths** (e.g., `<app-dir>/archive/`, `<subdir>/config/`, scratch dirs): never treat them as valid homes or silent fallbacks (`diagnose`).
- Anchor the canonical path in **one** shared loader/config module (e.g., `Path(__file__).resolve()...`) — **never duplicate the path formula across separate scripts**. Make every entrypoint import that single shared module (installing the package editable or setting `PYTHONPATH`/module invocation in the cron/unit so it imports cleanly from its real CWD).

## 3. Repoint callers, remove dead copies, & check schema writers
- Repoint every caller to the canonical home in the same change.
- Delete silent fallbacks (`diagnose`), dead shadow copies, and sole-support fixtures now (or move/quarantine archived data strictly out of any search path so no caller can read it).
- **Schema/format drift:** inspect every writer and existing/old persisted records before committing; share one schema definition across writers and readers and fail loudly on broken records.

## 4. Re-verify every real entrypoint from its real CWD (after editing)
- Re-run **each exact production entrypoint command itself in its exact original production working directory** (keep each service's real CWD — e.g., `<app-dir>` and `<app-dir>/jobs` — via `PYTHONPATH`/editable install rather than moving the CWD; trace an authorized run or isolate live writes safely rather than relying on bare `timeout`; never only `/tmp`, never `python3 -c "import ..."`, never an invented `--dry-run` flag, and never passing the old relative path into a helper) to prove all callers both resolve and load the canonical file and updated values/version.
- State in one line where the canonical source lives, what was repointed/removed, and the observed post-edit resolution per entrypoint.

## 5. Clean-control stop
When a single canonical root-anchored source already exists, no shadow copies exist, and real-CWD startup checks already prove every entrypoint resolves to that canonical path, apply the requested value update directly without refactoring the loader or running extra duplicate-hunting ceremony.

Done when: every real entrypoint is observed from its actual working directory before and after repointing (or confirmed already reaching the sole canonical home), and all shadow/fallback paths are removed.
