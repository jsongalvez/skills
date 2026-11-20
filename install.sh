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
#   ~/skills/install.sh --context FILE  also keep the `principles` list in FILE, your agent's
#                                    always-loaded context file (~/.claude/CLAUDE.md,
#                                    ~/.pi/agent/AGENTS.md, ...). The list only works in context.
#                                    FILE is remembered; every later run refreshes it.
#
# Each skill is linked under the `name:` in its SKILL.md. An entry already in
# the destination is replaced only when it is our link or holds the same files
# (a plain copy or a link to the same content); anything else is reported as a
# collision and left alone. Links into this repo whose skill is gone are removed.
#
# Env: CLAUDE_SKILLS_DIR (default ~/.claude/skills), SKILLS_NO_PULL=1 to skip the pull.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"

CTX_LIST="${XDG_CONFIG_HOME:-$HOME/.config}/skills/context-files"
new_ctx=()
while [ $# -gt 0 ]; do
  case "$1" in
    --relink-only) SKILLS_NO_PULL=1 ;;
    --context) [ $# -ge 2 ] || { echo "--context needs a file" >&2; exit 2; }; new_ctx+=("$2"); shift ;;
    *) echo "unknown argument: $1 (usage: install.sh [--relink-only] [--context FILE])" >&2; exit 2 ;;
  esac
  shift
done
export SKILLS_NO_PULL="${SKILLS_NO_PULL:-}"

if [ -z "${SKILLS_NO_PULL:-}" ] && git -C "$ROOT" remote get-url origin >/dev/null 2>&1; then
  git -C "$ROOT" pull -q --ff-only || echo "note: $ROOT did not fast-forward; using it as is" >&2
fi

# Repo hooks live in .githooks (commit-msg: a cut from own/*/SKILL.md needs a "Cuts:" line).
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

mkdir -p "$DEST"
declare -A seen
linked=0 kept=0 adopted=0 removed=0 collisions=0
while IFS= read -r dir; do
  n="$(skillname "$dir")"
  [ -n "$n" ] || { echo "no name: in $dir/SKILL.md" >&2; exit 1; }
  if [ -n "${seen[$n]:-}" ]; then echo "two skills named $n: ${seen[$n]} and $dir" >&2; exit 1; fi
  seen[$n]="$dir"
  t="$DEST/$n"
  if [ ! -e "$t" ] && [ ! -L "$t" ]; then
    ln -s "$dir" "$t"; linked=$((linked+1))
  elif [ -L "$t" ] && [ "$(readlink "$t")" = "$dir" ]; then
    kept=$((kept+1))
  elif [ -e "$t" ] && diff -rq "$t/" "$dir/" >/dev/null 2>&1; then
    rm -rf "$t"; ln -s "$dir" "$t"; adopted=$((adopted+1)); echo "adopted $n (same files)"
  else
    collisions=$((collisions+1)); echo "COLLISION $n: $t differs from $dir, left alone"
  fi
done < <(list)

for t in "$DEST"/*; do
  [ -L "$t" ] || continue
  case "$(readlink "$t")" in "$ROOT"/*) ;; *) continue ;; esac
  [ -e "$t" ] && [ -n "${seen[$(basename "$t")]:-}" ] && continue
  rm "$t"; removed=$((removed+1)); echo "removed $(basename "$t") (no longer in the repo)"
done

echo "skills: ${#seen[@]} in repo; $linked linked, $adopted adopted, $kept unchanged, $removed removed, $collisions collisions -> $DEST"

# The principles list lives in own/principles/SKILL.md (its only home). Each context file
# gets a copy of its body between markers; edit the skill, not the copy, and rerun.
mkdir -p "$(dirname "$CTX_LIST")"; touch "$CTX_LIST"
for f in "${new_ctx[@]}"; do
  f="$(realpath -m "$f")"; grep -qxF "$f" "$CTX_LIST" || echo "$f" >> "$CTX_LIST"
done
while IFS= read -r f; do
  [ -n "$f" ] || continue
  python3 - "$ROOT/own/principles/SKILL.md" "$f" <<'PY'
import re, sys, os
skill, target = sys.argv[1], sys.argv[2]
body = re.sub(r"\A---\n.*?\n---\n", "", open(skill).read(), flags=re.S).strip()
body = body.replace("(references/evidence.md)", "(" + os.path.join(os.path.dirname(skill), "references/evidence.md") + ")")
start, end = "<!-- principles:start (copy of own/principles/SKILL.md; edit there, rerun install.sh) -->", "<!-- principles:end -->"
block = f"{start}\n{body}\n{end}"
old = open(target).read() if os.path.exists(target) else ""
pat = re.compile(r"<!-- principles:start.*?<!-- principles:end -->", re.S)
new = pat.sub(lambda m: block, old) if pat.search(old) else (old.rstrip("\n") + "\n\n" + block + "\n").lstrip("\n")
if new != old:
    os.makedirs(os.path.dirname(target), exist_ok=True); open(target, "w").write(new)
print(f"principles -> {target}" + ("" if new != old else " (unchanged)"))
PY
done < "$CTX_LIST"

[ "$collisions" -eq 0 ] || exit 3
