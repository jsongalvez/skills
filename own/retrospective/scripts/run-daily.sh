#!/usr/bin/env bash
# Review each finished UTC day of agent sessions once, through the pathfinder entry point.
#
#   run-daily.sh            review every unreported day in the catch-up window (oldest first)
#   run-daily.sh --dry-run  print what it would do, run nothing
#   run-daily.sh --day YYYY-MM-DD   review that day even if a report exists (overwrites it)
#
# Idempotent: a day with a report is skipped; a day missed (machine off, quota gate) is
# picked up by the next run. Days run oldest first, so each report's "Previous report" is the
# day before it, not a stale one (2026-11-24 retro: a newest-first backfill compared Nov 20-23
# all against Nov 19). A quota refusal writes one log row per pending day and keeps
# $RETRO_STATE_DIR/pending.json (day, reason, attempts, backlog) until that day is reviewed. Settings come from $RETRO_CONFIG (default
# ~/.config/retrospective/config.sh); see ../README.md. Log text stays out of git: the
# digest lives in the state dir and the report in the report dir, both outside any repo.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CONFIG="${RETRO_CONFIG:-$HOME/.config/retrospective/config.sh}"
[ -f "$CONFIG" ] || { echo "no config at $CONFIG (see $HERE/../README.md)" >&2; exit 2; }

# Defaults; the config overrides any of these.
RETRO_LOG_GLOBS=()
RETRO_RECORD_GLOBS=()        # helper-run JSON records (task/state/report), optional
RETRO_REPOS=()               # git repos for --repo rework/bypass audit, optional
RETRO_USAGE_GLOBS=()          # optional per-call usage ledgers (set in host config)
RETRO_QUOTA_READINGS=""       # optional plan quota readings JSONL; empty = not recorded
RETRO_VALUE_LAKE=""           # optional value lake dir (records/jobs, runs); empty = not recorded
RETRO_VALUE_CMD=""            # optional shell command prefix matched to value lake runs
RETRO_SKILLS_SETTINGS=""      # optional settings.json 'skills' list; empty = opens only
RETRO_CUE_LOG=""              # optional cue log JSONL; empty = not recorded
RETRO_REPORT_DIR="$HOME/retrospectives"
RETRO_STATE_DIR="$HOME/.local/state/retrospective"
RETRO_CATCHUP_DAYS=7
RETRO_FIRST_DAY=""            # YYYY-MM-DD: days before it are never reviewed
RETRO_MODEL=""
RETRO_THINKING=medium
RETRO_TIMEOUT=1500            # seconds; the run's hard stop
RETRO_MAX_DIGEST_CHARS=80000  # the digest is the bulk of the model's input
RETRO_TOOLS=read            # comma list for pi --tools; bash only if the env note says read-only
RETRO_SANDBOX=""            # optional kernel RO sandbox for pi: "" (default) or "systemd-run"
RETRO_SANDBOX_RW=()         # extra writable paths inside RETRO_SANDBOX (e.g. ~/.pi/auth for OAuth lock/refresh)
RETRO_ENV_NOTE=""           # where this host already records things (helper records, bg logs, git, CLIs)
RETRO_QUOTA_CMD=""            # exit 0 = go; nonzero = skip; stdout = reason
RETRO_CWD="$HOME"             # where the run starts (its skills and AGENTS files load from here)
RETRO_ENTRY='/skill:design'
RETRO_AGENT_ARGS=()           # extra harness flags (e.g. extensions to load)
# shellcheck source=/dev/null
. "$CONFIG"

DRY=; ONLY=
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --day) ONLY="$2"; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

umask 077
mkdir -p "$RETRO_REPORT_DIR" "$RETRO_STATE_DIR/sessions"
exec 9>"$RETRO_STATE_DIR/lock"
flock -n 9 || { echo "another run holds the lock" >&2; exit 0; }
LOG="$RETRO_REPORT_DIR/log.md"
[ -f "$LOG" ] || printf '| when (UTC) | day | status | model | tokens | logged cost $ | route |\n|---|---|---|---|---|---|---|\n' > "$LOG"
note() { printf '| %s | %s | %s | %s | %s | %s | %s |\n' "$(date -u +%FT%TZ)" "$@" >> "$LOG"; }
# running.json: the day under review now, so a status page can show a run before it
# finishes. Written atomically before each pi call, removed after it and on any exit.
# pid is this runner's ($$): alive for the whole day, dead = the file is stale.
RUNNING="$RETRO_STATE_DIR/running.json"
trap 'rm -f "$RUNNING" "$RUNNING.tmp"' EXIT
trap 'exit 130' INT; trap 'exit 143' TERM HUP
running() {  # day model thinking remaining-days...
  python3 - "$RUNNING" "$$" "$RETRO_STATE_DIR/sessions" "$@" <<'PY'
import json, os, sys, time
path, pid, sessions, day, model, thinking, *rest = sys.argv[1:]
rec = {"day": day, "model": model, "thinking": thinking,
       "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "pid": int(pid), "session_dir": sessions, "remaining_days": rest}
with open(path + ".tmp", "w") as f:
    json.dump(rec, f)
os.replace(path + ".tmp", path)
PY
}

if [ -n "$ONLY" ]; then days=("$ONLY")
else
  days=()
  for i in $(seq "$RETRO_CATCHUP_DAYS" -1 1); do   # oldest first: each day's previous report exists before it runs
    d="$(date -u -d "-$i day" +%F)"
    [ -n "$RETRO_FIRST_DAY" ] && [[ "$d" < "$RETRO_FIRST_DAY" ]] && continue
    [ -f "$RETRO_REPORT_DIR/$d.md" ] || days+=("$d")
  done
fi
PENDING="$RETRO_STATE_DIR/pending.json"
# pending DAY REASON BACKLOG...: record a refusal; prints "new" the first time DAY is pending.
pending() {
  python3 - "$PENDING" "$@" <<'PY'
import json, os, sys, time
path, day, reason, *backlog = sys.argv[1:]
now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
try:
    rec = json.load(open(path))
except (OSError, ValueError):
    rec = {}
new = rec.get("day") != day
if new:
    rec = {"day": day, "first_utc": now, "attempts": 0}
rec.update(reason=reason, last_utc=now, attempts=rec["attempts"] + 1, backlog=backlog,
           disposition="pending: quota gate refused; the next scheduled run retries, oldest day first")
with open(path + ".tmp", "w") as f:
    json.dump(rec, f, indent=1)
os.replace(path + ".tmp", path)
print("new" if new else f"attempt {rec['attempts']}")
PY
}
[ ${#days[@]} -gt 0 ] || { rm -f "$PENDING"; echo "nothing to review"; exit 0; }

clear_pending() {  # DAY: its report exists, so a refusal recorded for it is settled
  [ -f "$PENDING" ] && grep -q "\"day\": \"$1\"" "$PENDING" && rm -f "$PENDING"
  return 0
}

for n in "${!days[@]}"; do
  day="${days[$n]}"
  since="${day}T00:00:00Z"; until="$(date -u -d "$day +1 day" +%F)T00:00:00Z"
  if [ -n "$DRY" ]; then echo "would review $day ($since → $until)"; continue; fi

  if [ -n "$RETRO_QUOTA_CMD" ] && ! reason="$(bash -c "$RETRO_QUOTA_CMD")"; then
    seen="$(pending "$day" "${reason:-quota gate}" "${days[@]:$n}")"
    [ "$seen" = new ] && note "$day" "pending: ${reason:-quota gate} (retried by later runs)" "-" "-" "-" "-"
    echo "pending $day ($seen): ${reason:-quota gate}"; exit 0   # later runs retry; nothing else today
  fi

  digest="$RETRO_STATE_DIR/$day.digest.md"
  rec_args=(); for g in "${RETRO_RECORD_GLOBS[@]}"; do rec_args+=(--records "$g"); done
  for r in "${RETRO_REPOS[@]}"; do rec_args+=(--repo "$r"); done
  for g in "${RETRO_USAGE_GLOBS[@]}"; do rec_args+=(--usage "$g"); done
  [ -n "$RETRO_QUOTA_READINGS" ] && rec_args+=(--quota "$RETRO_QUOTA_READINGS")
  [ -n "$RETRO_VALUE_LAKE" ] && rec_args+=(--lake "$RETRO_VALUE_LAKE")
  [ -n "$RETRO_VALUE_CMD" ] && rec_args+=(--value-cmd "$RETRO_VALUE_CMD")
  [ -n "$RETRO_SKILLS_SETTINGS" ] && rec_args+=(--settings "$RETRO_SKILLS_SETTINGS")
  [ -n "$RETRO_CUE_LOG" ] && rec_args+=(--cue-log "$RETRO_CUE_LOG")
  python3 "$HERE/digest.py" --since "$since" --until "$until" --max-chars "$RETRO_MAX_DIGEST_CHARS" --links "$RETRO_STATE_DIR/logs/$day" \
    "${rec_args[@]}" "${RETRO_LOG_GLOBS[@]}" > "$digest"
  # nothing ran, or only sessions that spent nothing (an /exit-only session): no model call (retro 2026-10-17 R1)
  if sed -n 3p "$digest" | grep -Eq '^0 processes|, 0 background commands, 0 tokens in all'; then
    printf '# %s\n\nNo agent sessions in this window.\n' "$day" > "$RETRO_REPORT_DIR/$day.md"
    clear_pending "$day"; note "$day" "empty" "-" "0" "0.00" "-"; continue
  fi
  prev="$(ls "$RETRO_REPORT_DIR"/????-??-??.md 2>/dev/null | grep -v "/$day.md" | sort | awk -v d="$RETRO_REPORT_DIR/$day.md" '$0 < d' | tail -1 || true)"

  prompt="$RETRO_ENTRY daily retrospective of the past 24h of agent sessions: $since to $until.
Scheduled run: nobody reviews your result before it lands, nobody is present to answer, and you must not modify any file.
Session digest (already extracted and redacted; it points where to look, judge from the logs): $digest
Previous report: ${prev:-none}
Session logs, read-only: ${RETRO_LOG_GLOBS[*]}${RETRO_ENV_NOTE:+
$RETRO_ENV_NOTE}
Reply with the report markdown only; it will be saved as $RETRO_REPORT_DIR/$day.md."

  before="$(ls -t "$RETRO_STATE_DIR/sessions" 2>/dev/null | head -1 || true)"
  model_args=(); [ -n "$RETRO_MODEL" ] && model_args=(--model "$RETRO_MODEL")
  out="$RETRO_STATE_DIR/$day.out"
  status=ok
  running "$day" "${RETRO_MODEL:-default}" "$RETRO_THINKING" "${days[@]:$((n + 1))}"
  pi_bin="$(command -v pi || echo pi)"
  pi_cmd=("$pi_bin" -p "${model_args[@]}" --thinking "$RETRO_THINKING"
          --tools "$RETRO_TOOLS" --session-dir "$RETRO_STATE_DIR/sessions" "${RETRO_AGENT_ARGS[@]}" "$prompt")
  if [ "$RETRO_SANDBOX" = systemd-run ]; then
    sbx_agent="$RETRO_STATE_DIR/pi-agent"
    mkdir -p "$sbx_agent"
    for f in settings.json AGENTS.md auth.json models-store.json skills themes npm; do
      [ -e "$HOME/.pi/agent/$f" ] && ln -sfn "$HOME/.pi/agent/$f" "$sbx_agent/$f"
    done
    rw_args=(-p "ReadWritePaths=$RETRO_STATE_DIR/sessions" -p "ReadWritePaths=$sbx_agent")
    for p in "${RETRO_SANDBOX_RW[@]}"; do rw_args+=(-p "ReadWritePaths=$p"); done
    timeout "$RETRO_TIMEOUT" sudo systemd-run --wait --pipe --collect --quiet \
        --uid="$(id -u)" --gid="$(id -g)" --working-directory="$RETRO_CWD" \
        --setenv="HOME=$HOME" --setenv="PATH=$PATH" \
        --setenv="PI_CODING_AGENT_DIR=$sbx_agent" \
        -p ProtectSystem=strict -p ProtectHome=read-only -p PrivateTmp=yes \
        "${rw_args[@]}" -- "${pi_cmd[@]}" > "$out" 2>"$out.err" \
      || status="failed (exit $?)"
  else
    (cd "$RETRO_CWD" && timeout "$RETRO_TIMEOUT" "${pi_cmd[@]}") > "$out" 2>"$out.err" \
      || status="failed (exit $?)"
  fi
  rm -f "$RUNNING"
  session="$(ls -t "$RETRO_STATE_DIR/sessions"/*.jsonl 2>/dev/null | head -1 || true)"
  [ "$(basename "${session:-x}")" = "$before" ] && session=
  read -r tokens cost route < <(python3 - "${session:-}" <<'PY'
import json, sys, re
p = sys.argv[1]
tok = cost = 0; reads = []
if p:
    for line in open(p, errors="replace"):
        try: d = json.loads(line)
        except ValueError: continue
        m = d.get("message") or {}
        if m.get("role") == "assistant":
            u = m.get("usage") or {}
            tok += int(u.get("totalTokens") or 0); cost += float((u.get("cost") or {}).get("total") or 0)
            for c in m.get("content") or []:
                if isinstance(c, dict) and c.get("type") == "toolCall":
                    reads += re.findall(r"([\w-]+)/SKILL\.md", json.dumps(c.get("arguments")))
route = ">".join(dict.fromkeys(reads)) or "none-read"
print(tok, f"{cost:.2f}", route)
PY
)
  if [ "$status" = ok ] && [ -s "$out" ]; then
    python3 "$HERE/digest.py" --scrub < "$out" > "$RETRO_REPORT_DIR/$day.md"
    clear_pending "$day"
    # latest = newest day on disk, not the last one processed (--day can rerun an old day)
    newest=$(cd "$RETRO_REPORT_DIR" && ls 20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].md 2>/dev/null | sort | tail -1)
    [ -n "$newest" ] && ln -sfn "$newest" "$RETRO_REPORT_DIR/latest.md"
  else
    [ "$status" = ok ] && status="failed (empty answer)"
  fi
  note "$day" "$status" "${RETRO_MODEL:-default}" "$tokens" "$cost" "$route"
  echo "$day: $status, $tokens tokens, logged \$$cost, skills read: $route"
  [ "$status" = ok ] || exit 1
done
