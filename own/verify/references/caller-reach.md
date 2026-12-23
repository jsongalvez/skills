# Single-Source Real-CWD Caller-Reach Proof

Open when verifying, renaming, or changing a shared rule, config, pricing/rate table, constant, path, or schema relied on by multiple entrypoints. Single source of truth requires **reach**: proving what every real caller actually loads from its real starting directory.

If one canonical root-anchored home already exists, zero shadow copies exist, and real-CWD startup checks already confirm every entrypoint loads it, apply the update directly without extra refactoring.

## 1. Enumerate Every Real Entrypoint & Starting Directory
List every production entrypoint—systemd units, cron jobs, CLIs, web servers, scripts, hooks, other repos—with its **exact production working directory, user/env, and command**.

## 2. Observe Each Entrypoint From Its Real CWD (Before Editing)
- Run **each exact production entrypoint command in its exact production working directory** (e.g., `cd <app-dir> && strace -f -e trace=openat <real-cmd>` on Linux, `fs_usage` on macOS, or printing resolved realpath + loaded value).
- Isolate live side effects by tracing an already-authorized run or stripping live DB/write credentials toward a scratch DB while preserving exact real-CWD path resolution. **Never** rely on bare `timeout` to stop a write-capable job; if neither safe option is available, mark that caller `unverified`.
- **Rejected substitutes (not proof):** grep alone, file counts, `python3 -c "import ..."`, `/tmp` copies, or invented flags like `--dry-run`.
- Opening a file proves path resolution, not accepted content (a parser can fail and fall back silently)—confirm the loaded value/version as well.

## 3. Establish One Root-Anchored Home & Delete Copies
- Pick the owning layer reachable by every caller; dismiss shadow, archived, scratch, or CWD-only copies as homes or fallbacks ([diagnose](../../diagnose/SKILL.md)).
- Compute the path in **one** shared loader anchored to the loader's own location (`Path(__file__).resolve()...`)—never duplicate the path formula across scripts. For cross-language callers, generate the copy from the home or query a single command.
- Repoint all callers, delete shadow copies, fallback search paths, and sole-support fixtures in the same change (or quarantine archives outside every search path), and check all writers + existing stored records for schema drift.

## 4. Re-Verify Every Entrypoint From Its Real CWD (After Editing)
Re-run every exact production entrypoint in its exact original working directory (preserving each service's real CWD via package install / `PYTHONPATH`) and confirm every caller resolves and loads the canonical home and updated value. Report where the single source lives, what moved/deleted, and each caller's post-edit load proof.
