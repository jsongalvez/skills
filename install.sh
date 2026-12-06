#!/usr/bin/env bash
# Link every skill in this repo into ~/.claude/skills. Safe to rerun.
#
# Fresh machine:
#   gh repo clone jsongalvez/skills ~/skills && ~/skills/install.sh
# Later:
#   ~/skills/install.sh              pulls, then relinks
#   ~/skills/install.sh --relink-only relinks only (sets SKILLS_NO_PULL=1; the flag is the
#                                    one spell of the same switch, so a caller that prunes a
#                                    skill can relink without reaching the network)
#   ~/skills/install.sh --context FILE  also keep the always-on skills (CONTEXT_SKILLS:
#                                    principles; SKILLS_CONTEXT overrides) in FILE, your agent's
#                                    always-loaded context file (~/.claude/CLAUDE.md,
#                                    ~/.pi/agent/AGENTS.md, ...). The list only works in context.
#                                    FILE is remembered; every later run refreshes it.
#   ~/skills/install.sh --hooks <pi|claude|agy|all>  wire the unified runtime policy engine hooks
#                                    idempotently (seeds ~/.config/skills/policy.json in observe mode
#                                    if absent, never clobbering existing user settings).
#   ~/skills/install.sh --check-tools [name...]   check host CLI tools listed in tools.tsv
#   ~/skills/install.sh --install-tools [--dry-run] [name...]  install missing tools from tools.tsv
#
# Each skill is linked under the `name:` in its SKILL.md. An entry already in
# the destination is replaced only when it is our link or holds the same files
# (a plain copy or a link to the same content); anything else is reported as a
# collision and left alone. Links into this repo whose skill is gone are removed.
#
# Env: CLAUDE_SKILLS_DIR (default ~/.claude/skills), AGENTS_SKILLS_DIR (default ~/.agents/skills;
#      set to "none" to skip), BIN_DIR (default ~/.local/bin for `skills-maintain`; "none" to skip),
#      SKILLS_NO_PULL=1 to skip the pull, SKILLS_VENDOR (vendor skills to link, space-separated names or
#      "all"; default only writing-for-agents, the one vendor skill own/ skills point to: every linked
#      skill's description costs tokens on every turn in Claude Code, agy and other readers of these folders).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
AGENTS_DEST="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"
BIN_DEST="${BIN_DIR:-$HOME/.local/bin}"

CTX_LIST="${XDG_CONFIG_HOME:-$HOME/.config}/skills/context-files"
new_ctx=()
hook_targets=()
while [ $# -gt 0 ]; do
  case "$1" in
    --relink-only) SKILLS_NO_PULL=1 ;;
    --context) [ $# -ge 2 ] || { echo "--context needs a file" >&2; exit 2; }; new_ctx+=("$2"); shift ;;
    --hooks) [ $# -ge 2 ] || { echo "--hooks needs pi, claude, agy, or all" >&2; exit 2; }; hook_targets+=("$2"); shift ;;
    --check-tools) shift; exec python3 "$ROOT/tools/deps/deps.py" check "$@" ;;
    --install-tools) shift; exec python3 "$ROOT/tools/deps/deps.py" install "$@" ;;
    *) echo "unknown argument: $1 (usage: install.sh [--relink-only] [--context FILE] [--hooks pi|claude|agy|all] | --check-tools [tool...] | --install-tools [--dry-run] [tool...])" >&2; exit 2 ;;
  esac
  shift
done
export SKILLS_NO_PULL="${SKILLS_NO_PULL:-}"

if [ -z "${SKILLS_NO_PULL:-}" ] && git -C "$ROOT" remote get-url origin >/dev/null 2>&1; then
  git -C "$ROOT" pull -q --ff-only || echo "note: $ROOT did not fast-forward; using it as is" >&2
fi

# Repo hooks live in .githooks (commit-msg: a cut from own/*/SKILL.md needs a "Cuts:" line; pre-commit: gitleaks).
git -C "$ROOT" config core.hooksPath .githooks

# name<TAB>dir for every skill: own/*, then each vendor's SKILLS glob.
list() {
  local d
  for d in "$ROOT"/own/*/; do [ -f "$d/SKILL.md" ] && printf '%s\n' "${d%/}"; done
  for u in "$ROOT"/vendor/*/UPSTREAM; do
    (SKILLS=; . "$u"; v="$(dirname "$u")"
     for d in "$v"/$SKILLS/; do [ -f "$d/SKILL.md" ] && printf '%s\n' "${d%/}"; done)
  done
}
skillname() { sed -n '/^---$/,/^---$/{s/^name: *//p}' "$1/SKILL.md" | head -1 | tr -d "\"'" ; }

VENDOR_LOAD=" ${SKILLS_VENDOR:-writing-for-agents} "
declare -A seen
while IFS= read -r dir; do
  n="$(skillname "$dir")"
  [ -n "$n" ] || { echo "no name: in $dir/SKILL.md" >&2; exit 1; }
  case "$dir" in "$ROOT"/vendor/*) [ "$VENDOR_LOAD" = " all " ] || [[ "$VENDOR_LOAD" == *" $n "* ]] || continue ;; esac
  if [ -n "${seen[$n]:-}" ]; then echo "two skills named $n: ${seen[$n]} and $dir" >&2; exit 1; fi
  seen[$n]="$dir"
done < <(list)

collisions=0
link_into() {
  local target_dir="$1" linked=0 kept=0 adopted=0 removed=0 local_col=0
  mkdir -p "$target_dir"
  for n in "${!seen[@]}"; do
    local dir="${seen[$n]}" t="$target_dir/$n"
    if [ ! -e "$t" ] && [ ! -L "$t" ]; then
      ln -s "$dir" "$t"; linked=$((linked+1))
    elif [ -L "$t" ] && [ "$(readlink "$t")" = "$dir" ]; then
      kept=$((kept+1))
    elif [ -e "$t" ] && diff -rq "$t/" "$dir/" >/dev/null 2>&1; then
      rm -rf "$t"; ln -s "$dir" "$t"; adopted=$((adopted+1)); echo "adopted $n (same files)"
    else
      local_col=$((local_col+1)); echo "COLLISION $n: $t differs from $dir, left alone"
    fi
  done
  for t in "$target_dir"/*; do
    [ -L "$t" ] || continue
    case "$(readlink "$t")" in "$ROOT"/*) ;; *) continue ;; esac
    [ -e "$t" ] && [ -n "${seen[$(basename "$t")]:-}" ] && continue
    rm "$t"; removed=$((removed+1)); echo "removed $(basename "$t") (no longer in the repo)"
  done
  collisions=$((collisions + local_col))
  echo "skills: ${#seen[@]} in repo; $linked linked, $adopted adopted, $kept unchanged, $removed removed, $local_col collisions -> $target_dir"
}

link_into "$DEST"
if [ "$AGENTS_DEST" != "none" ] && [ "$(realpath -m "$AGENTS_DEST")" != "$(realpath -m "$DEST")" ]; then
  link_into "$AGENTS_DEST"
fi

# Portable CLI (`skills-maintain`, `worker-dispatch`) linked into $BIN_DEST; host-specific `optchat-mem` only when pi-optchat exists.
link_bin() {
  local name="$1" src="$2"
  [ "$BIN_DEST" != "none" ] && [ -f "$src" ] || return 0
  mkdir -p "$BIN_DEST"
  chmod +x "$src"
  local bin_target="$BIN_DEST/$name"
  if [ ! -e "$bin_target" ] && [ ! -L "$bin_target" ]; then
    ln -s "$src" "$bin_target"
    echo "cli: linked $name -> $bin_target"
  elif [ -L "$bin_target" ] && [ "$(readlink "$bin_target")" = "$src" ]; then
    echo "cli: $name unchanged -> $bin_target"
  else
    collisions=$((collisions + 1))
    echo "COLLISION $name: $bin_target differs from $src, left alone"
  fi
}
link_bin skills-maintain "$ROOT/tools/maintain/maintain.py"
link_bin worker-dispatch "$ROOT/tools/worker-dispatch/worker_dispatch.py"
if [ -d "$HOME/Work/pi-optchat" ]; then
  link_bin optchat-mem "$ROOT/tools/optchat-agy/optchat-mem"
fi

# pi loads skills from the "skills" list in its settings; its own/ entries are derived from the
# tracked own/*/SKILL.md (others kept), so a new or retired skill needs no hand edit there. Our links in
# $AGENTS_DEST are hidden from pi by one derived "!" entry, so vendor packs don't load on every turn.
AGENTS_SKILLS_DIR="$AGENTS_DEST" python3 "$ROOT/tools/derive/derive.py" pi-settings "${PI_SETTINGS:-$HOME/.pi/agent/settings.json}"

# Optional unified runtime policy hook wiring (--hooks pi|claude|agy|all).
if [ "${#hook_targets[@]}" -gt 0 ] && [ -f "$ROOT/runtime/policy_engine.py" ]; then
  for adapter in "$ROOT/runtime/adapters/claude-policy" "$ROOT/runtime/adapters/agy-policy"; do
    [ -f "$adapter" ] && chmod +x "$adapter"
  done
  python3 "$ROOT/runtime/policy_engine.py" install-hooks --root "$ROOT" "${hook_targets[@]}"
fi

# Always-on skills (CONTEXT_SKILLS, in order) live only in own/<name>/SKILL.md. Each context file
# gets a copy of each body between markers; edit the skill, not the copy, and rerun.
CONTEXT_SKILLS="${SKILLS_CONTEXT:-principles}"
mkdir -p "$(dirname "$CTX_LIST")"; touch "$CTX_LIST"
for f in "${new_ctx[@]}"; do
  f="$(realpath -m "$f")"; grep -qxF "$f" "$CTX_LIST" || echo "$f" >> "$CTX_LIST"
done
while IFS= read -r f; do
  [ -n "$f" ] || continue
  python3 - "$ROOT/own" "$f" $CONTEXT_SKILLS <<'PY'
import re, sys, os
own, target, names = sys.argv[1], sys.argv[2], sys.argv[3:]
old = open(target).read() if os.path.exists(target) else ""
new = old
for name in names:
    skill = os.path.join(own, name, "SKILL.md")
    body = re.sub(r"\A---\n.*?\n---\n", "", open(skill).read(), flags=re.S).strip()
    body = body.replace("(references/", "(" + os.path.join(own, name, "references") + "/")
    start = f"<!-- {name}:start (copy of own/{name}/SKILL.md; edit there, rerun install.sh) -->"
    end = f"<!-- {name}:end -->"
    block = f"{start}\n{body}\n{end}"
    pat = re.compile(rf"<!-- {re.escape(name)}:start.*?<!-- {re.escape(name)}:end -->", re.S)
    new = pat.sub(lambda m: block, new) if pat.search(new) else (new.rstrip("\n") + "\n\n" + block + "\n").lstrip("\n")
if new != old:
    os.makedirs(os.path.dirname(target), exist_ok=True); open(target, "w").write(new)
print(f"{' '.join(names)} -> {target}" + ("" if new != old else " (unchanged)"))
PY
done < "$CTX_LIST"

[ "$collisions" -eq 0 ] || exit 3
