#!/usr/bin/env bash
# Link this repo's skills and commands into your home folder. Safe to rerun: it updates and removes only
# links that point into this repo, and leaves anything of yours alone (exit 3 if a name is taken).
#
# Fresh machine:
#   git clone https://github.com/jsongalvez/skills.git ~/skills && ~/skills/install.sh
# Later:
#   ~/skills/install.sh                  pull, then relink
#   ~/skills/install.sh --relink-only    relink without pulling
#   ~/skills/install.sh --context FILE   also copy the always-on router into FILE, now and on every later run
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
AGENTS_DEST="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"
BIN_DEST="${BIN_DIR:-$HOME/.local/bin}"

CTX_LIST="${XDG_CONFIG_HOME:-$HOME/.config}/skills/context-files"
new_ctx=()
args=("$@")
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help)
      cat <<'USAGE'
Usage: install.sh [--relink-only] [--context FILE]
  --relink-only    relink without pulling
  --context FILE   copy the always-on router into FILE, an agent's global instructions file
                   (such as ~/.claude/CLAUDE.md), now and on every later run
The router links every other skill by absolute path, so an agent can open them from any project.
USAGE
      exit 0 ;;
    --relink-only) SKILLS_NO_PULL=1 ;;
    --context) [ $# -ge 2 ] || { echo "--context needs a file" >&2; exit 2; }; new_ctx+=("$2"); shift ;;
    *) echo "unknown argument: $1 (see install.sh --help)" >&2; exit 2 ;;
  esac
  shift
done

if [ -z "${SKILLS_NO_PULL:-}" ] && git -C "$ROOT" remote get-url origin >/dev/null 2>&1; then
  git -C "$ROOT" pull -q --ff-only || echo "note: $ROOT did not fast-forward; using it as is" >&2
  # The pull may have brought a newer installer; run that one, not the text bash already loaded.
  SKILLS_NO_PULL=1 exec bash "$ROOT/install.sh" ${args[@]+"${args[@]}"}
fi

git -C "$ROOT" config core.hooksPath .githooks

list() {
  local d
  for d in "$ROOT"/own/*/; do [ -f "$d/SKILL.md" ] && printf '%s\n' "${d%/}"; done
}
skillname() { sed -n '/^---$/,/^---$/{s/^name: *//p;}' "$1/SKILL.md" | head -1 | tr -d "\"'" ; }
normpath() { python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"; }

seen_names=()
seen_dirs=()
seen_dir() {
  local i
  for ((i = 0; i < ${#seen_names[@]}; i++)); do
    if [ "${seen_names[$i]}" = "$1" ]; then
      printf '%s\n' "${seen_dirs[$i]}"
      return 0
    fi
  done
  return 1
}
while IFS= read -r dir; do
  n="$(skillname "$dir")"
  [ -n "$n" ] || { echo "no name: in $dir/SKILL.md" >&2; exit 1; }
  if prev="$(seen_dir "$n")"; then echo "two skills named $n: $prev and $dir" >&2; exit 1; fi
  seen_names+=("$n")
  seen_dirs+=("$dir")
done < <(list)

collisions=0
link_into() {
  local target_dir="$1" linked=0 kept=0 adopted=0 removed=0 local_col=0 i
  mkdir -p "$target_dir"
  for ((i = 0; i < ${#seen_names[@]}; i++)); do
    local n="${seen_names[$i]}" dir="${seen_dirs[$i]}"
    local t="$target_dir/$n"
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
    [ -e "$t" ] && seen_dir "$(basename "$t")" >/dev/null && continue
    rm "$t"; removed=$((removed+1)); echo "removed $(basename "$t") (no longer in the repo)"
  done
  collisions=$((collisions + local_col))
  echo "skills: ${#seen_names[@]} in repo; $linked linked, $adopted adopted, $kept unchanged, $removed removed, $local_col collisions -> $target_dir"
}

link_into "$DEST"
if [ "$AGENTS_DEST" != "none" ] && [ "$(normpath "$AGENTS_DEST")" != "$(normpath "$DEST")" ]; then
  link_into "$AGENTS_DEST"
fi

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
link_bin worker-dispatch "$ROOT/tools/worker-dispatch/worker_dispatch.py"
link_bin skills-digest "$ROOT/own/retrospective/scripts/digest.py"
if [ "$BIN_DEST" != "none" ]; then
  for t in "$BIN_DEST"/*; do  # commands this repo used to ship; a dead link of anyone else's is theirs to fix
    [ -L "$t" ] && [ ! -e "$t" ] || continue
    case "$(readlink "$t")" in "$ROOT"/*) rm "$t"; echo "cli: removed $(basename "$t") (no longer in the repo)" ;; esac
  done
fi

AGENTS_SKILLS_DIR="$AGENTS_DEST" python3 "$ROOT/tools/derive/derive.py" pi-settings "${PI_SETTINGS:-$HOME/.pi/agent/settings.json}"

CONTEXT_SKILLS="${SKILLS_CONTEXT:-principles}"
mkdir -p "$(dirname "$CTX_LIST")"; touch "$CTX_LIST"
for f in ${new_ctx[@]+"${new_ctx[@]}"}; do
  f="$(normpath "$f")"; grep -qxF "$f" "$CTX_LIST" || echo "$f" >> "$CTX_LIST"
done
while IFS= read -r f; do
  [ -n "$f" ] || continue
  python3 - "$ROOT/own" "$f" $CONTEXT_SKILLS <<'PY'
import re, sys, os, tempfile
own, target, names = sys.argv[1], sys.argv[2], sys.argv[3:]
old = open(target, encoding="utf-8", newline="").read() if os.path.exists(target) else ""
new = old
for name in names:
    skill = os.path.join(own, name, "SKILL.md")
    body = re.sub(r"\A---\n.*?\n---\n", "", open(skill, encoding="utf-8").read(), flags=re.S).strip()
    skill_dir = os.path.join(own, name)
    body = re.sub(
        r"\]\((?!https?://|mailto:|#|/)([^)\s]+)\)",
        lambda m: "](" + os.path.normpath(os.path.join(skill_dir, m.group(1))) + ")",
        body,
    )
    start = f"<!-- {name}:start (copy of own/{name}/SKILL.md; edit there, rerun install.sh) -->"
    end = f"<!-- {name}:end -->"
    block = f"{start}\n{body}\n{end}"
    pat = re.compile(rf"<!-- {re.escape(name)}:start.*?<!-- {re.escape(name)}:end -->", re.S)
    new = pat.sub(lambda m: block, new) if pat.search(new) else (new.rstrip("\n") + "\n\n" + block + "\n").lstrip("\n")
if new != old:
    target_dir = os.path.dirname(os.path.abspath(target))
    os.makedirs(target_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target_dir, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
print(f"{' '.join(names)} -> {target}" + ("" if new != old else " (unchanged)"))
PY
done < "$CTX_LIST"

[ "$collisions" -eq 0 ] || exit 3
