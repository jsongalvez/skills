#!/usr/bin/env bash
# Link every skill in this repo into ~/.claude/skills and optionally wire runtime policy hooks.
# Safe to rerun (idempotent, non-clobbering).
#
# Fresh machine:
#   gh repo clone jsongalvez/skills ~/skills && ~/skills/install.sh
# Later:
#   ~/skills/install.sh                         pulls, then relinks
#   ~/skills/install.sh --relink-only           relinks only (sets SKILLS_NO_PULL=1)
#   ~/skills/install.sh --context FILE          syncs always-on skills into FILE
#   ~/skills/install.sh --hooks <pi|claude|agy|all>  wire runtime/policy_engine.py hooks (repeatable or comma-separated)
#   ~/skills/install.sh --check-tools [name...] check host CLI tools listed in tools.tsv
#   ~/skills/install.sh --install-tools [--dry-run] [name...]  install missing tools from tools.tsv
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
AGENTS_DEST="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"
BIN_DEST="${BIN_DIR:-$HOME/.local/bin}"

CTX_LIST="${XDG_CONFIG_HOME:-$HOME/.config}/skills/context-files"
POLICY_CFG="${SKILLS_POLICY_CONFIG:-${XDG_CONFIG_HOME:-$HOME/.config}/skills/policy.json}"
new_ctx=()
hook_targets=()
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help)
      cat <<'USAGE'
Usage: install.sh [--relink-only] [--context FILE] [--hooks pi|claude|agy|all]
       install.sh --check-tools [name...] | --install-tools [--dry-run] [name...]
Optional internal host setup. Never required of downstream contributors.
--context injects text only, not a skill resolver or proof a host loaded skills.
USAGE
      exit 0 ;;
    --relink-only) SKILLS_NO_PULL=1 ;;
    --context) [ $# -ge 2 ] || { echo "--context needs a file" >&2; exit 2; }; new_ctx+=("$2"); shift ;;
    --hooks)
      [ $# -ge 2 ] || { echo "--hooks needs a target (pi|claude|agy|all)" >&2; exit 2; }
      IFS=',' read -r -a _ht <<< "$2"
      for _t in "${_ht[@]}"; do
        case "$_t" in
          pi|claude|agy) hook_targets+=("$_t") ;;
          all) hook_targets+=("pi" "claude" "agy") ;;
          *) echo "unknown --hooks target: $_t (expected pi, claude, agy, or all)" >&2; exit 2 ;;
        esac
      done
      shift
      ;;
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
link_bin skills-maintain "$ROOT/tools/maintain/maintain.py"
link_bin worker-dispatch "$ROOT/tools/worker-dispatch/worker_dispatch.py"
link_bin skills-handoff "$ROOT/tools/handoff/handoff.py"

AGENTS_SKILLS_DIR="$AGENTS_DEST" python3 "$ROOT/tools/derive/derive.py" pi-settings "${PI_SETTINGS:-$HOME/.pi/agent/settings.json}"

# Optional runtime policy hooks wiring (--hooks pi|claude|agy|all): idempotent & non-clobbering.
if [ "${#hook_targets[@]}" -gt 0 ]; then
  chmod +x "$ROOT/runtime/policy_engine.py" "$ROOT/runtime/adapters/claude-policy" "$ROOT/runtime/adapters/agy-policy" 2>/dev/null || true
  if [ ! -f "$POLICY_CFG" ] && [ -f "$ROOT/templates/policy.json" ]; then
    mkdir -p "$(dirname "$POLICY_CFG")"
    cp "$ROOT/templates/policy.json" "$POLICY_CFG"
    echo "policy: seeded $POLICY_CFG (mode: observe)"
  fi
  python3 - "$ROOT" "${PI_SETTINGS:-$HOME/.pi/agent/settings.json}" "${CLAUDE_SETTINGS:-$HOME/.claude/settings.json}" "${AGY_HOOKS:-$HOME/.gemini/config/hooks.json}" "${hook_targets[@]}" <<'PY'
import json, os, sys

root, pi_path, claude_path, agy_path, *targets = sys.argv[1:]
seen_targets = []
for t in targets:
    if t not in seen_targets:
        seen_targets.append(t)

def load_json(path):
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {}

def save_if_changed(path, data, old_text):
    new_text = json.dumps(data, indent=2) + "\n"
    if new_text == old_text:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new_text)
    return True

for target in seen_targets:
    if target == "pi":
        old = open(pi_path, encoding="utf-8").read() if os.path.isfile(pi_path) else ""
        data = load_json(pi_path)
        exts = list(data.get("extensions") or [])
        ext_abs = os.path.join(root, "runtime", "adapters", "pi-policy.ts")
        home = os.path.expanduser("~")
        ext_entry = ("~" + ext_abs[len(home):]) if ext_abs.startswith(home + "/") else ext_abs
        if not any(os.path.expanduser(e) == ext_abs for e in exts):
            exts.append(ext_entry)
        data["extensions"] = exts
        changed = save_if_changed(pi_path, data, old)
        print(f"hooks[pi] -> {pi_path}" + ("" if changed else " (unchanged)"))

    elif target == "claude":
        old = open(claude_path, encoding="utf-8").read() if os.path.isfile(claude_path) else ""
        data = load_json(claude_path)
        hooks = dict(data.get("hooks") or {})
        shim = os.path.join(root, "runtime", "adapters", "claude-policy")
        spec = [
            ("SessionStart", None, f"bash {shim} session-start"),
            ("UserPromptSubmit", None, f"bash {shim} prompt"),
            ("PreToolUse", "*", f"bash {shim} pre-tool"),
            ("PostToolUse", "*", f"bash {shim} post-tool"),
            ("Stop", None, f"bash {shim} stop"),
        ]
        for ev, matcher, cmd in spec:
            entries = list(hooks.get(ev) or [])
            exists = any(
                isinstance(e, dict)
                and any(isinstance(h, dict) and h.get("command") == cmd for h in (e.get("hooks") or []))
                for e in entries
            )
            if not exists:
                item = {"hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
                if matcher is not None:
                    item["matcher"] = matcher
                entries.append(item)
            hooks[ev] = entries
        data["hooks"] = hooks
        changed = save_if_changed(claude_path, data, old)
        print(f"hooks[claude] -> {claude_path}" + ("" if changed else " (unchanged)"))

    elif target == "agy":
        old = open(agy_path, encoding="utf-8").read() if os.path.isfile(agy_path) else ""
        data = load_json(agy_path)
        shim = os.path.join(root, "runtime", "adapters", "agy-policy")
        group = dict(data.get("skills-policy") or {})
        spec = [
            ("SessionStart", None, f"bash {shim} session-start"),
            ("PreInvocation", None, f"bash {shim} pre-invocation"),
            ("PreToolUse", "*", f"bash {shim} pre-tool"),
            ("PostToolUse", "*", f"bash {shim} post-tool"),
            ("Stop", None, f"bash {shim} stop"),
        ]
        for ev, matcher, cmd in spec:
            entries = list(group.get(ev) or [])
            exists = any(
                isinstance(e, dict)
                and any(isinstance(h, dict) and h.get("command") == cmd for h in (e.get("hooks") or []))
                for e in entries
            )
            if not exists:
                item = {"hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
                if matcher is not None:
                    item["matcher"] = matcher
                entries.append(item)
            group[ev] = entries
        data["skills-policy"] = group
        changed = save_if_changed(agy_path, data, old)
        print(f"hooks[agy] -> {agy_path}" + ("" if changed else " (unchanged)"))
PY
fi

CONTEXT_SKILLS="${SKILLS_CONTEXT:-principles}"
mkdir -p "$(dirname "$CTX_LIST")"; touch "$CTX_LIST"
for f in ${new_ctx[@]+"${new_ctx[@]}"}; do
  f="$(normpath "$f")"; grep -qxF "$f" "$CTX_LIST" || echo "$f" >> "$CTX_LIST"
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
    os.makedirs(os.path.dirname(target), exist_ok=True); open(target, "w").write(new)
print(f"{' '.join(names)} -> {target}" + ("" if new != old else " (unchanged)"))
PY
done < "$CTX_LIST"

[ "$collisions" -eq 0 ] || exit 3
