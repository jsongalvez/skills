#!/usr/bin/env bash
# install.sh contract test, in a throwaway HOME:
#   idempotent     a second run leaves every file, link and byte in HOME as the first left them;
#   non-clobbering user skills, edited copies, private context lines, unrelated pi/claude/agy hooks
#                  and custom policy.json survive byte for byte.
# Never touches the network (--relink-only) or the real HOME. Run: bash tools/test_install.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
fail=0
bad() { echo "FAIL $*"; fail=1; }
ok() { echo "ok   $*"; }
snap() {
  python3 - "$1" <<'PY'
import hashlib, os, stat, sys
base = sys.argv[1]
entries, files = [], []
for cur, dirs, fnames in os.walk(base, followlinks=False):
    dirs.sort(); fnames.sort()
    rel = os.path.relpath(cur, base)
    entries.append(("." if rel == "." else "./" + rel, "d", ""))
    for name in sorted(dirs + fnames):
        p = os.path.join(cur, name)
        st = os.lstat(p)
        rp = "./" + os.path.relpath(p, base)
        if stat.S_ISLNK(st.st_mode):
            entries.append((rp, "l", os.readlink(p)))
        elif stat.S_ISREG(st.st_mode):
            entries.append((rp, "f", ""))
            files.append((rp, p))
for rp, kind, target in sorted(set(entries)):
    print(f"{rp} {kind} {target}")
for rp, p in sorted(files):
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"{h}  {rp}")
PY
}
run() { env -i PATH="$PATH" HOME="$1" bash "$ROOT/install.sh" --relink-only "${@:2}"; }

run "$T/clean" --help > "$T/help"
grep -q 'not a skill resolver or proof a host loaded skills' "$T/help" && [ ! -e "$T/clean" ] \
  && ok "help names context boundary without installing" || bad "help contract"
awk -F '\t' '$1=="uv" && NF==6 && $2=="optional" {uv++} $1=="gitleaks" && $2=="required" {gl++}
    END {exit !(uv==1 && gl==1)}' "$ROOT/tools.tsv" || bad "tool manifest contract"

# --- A: clean HOME with a user's own things beside ours
A="$T/a"; mkdir -p "$A/.claude/skills/mine" "$A/.pi/agent" "$A/.gemini/config"
printf -- '---\nname: mine\ndescription: mine\n---\nmy own skill\n' > "$A/.claude/skills/mine/SKILL.md"
printf '# my rules\nprivate line kept\n' > "$A/AGENTS.md"
printf '{\n  "theme": "dark",\n  "skills": ["/opt/other-skill"]\n}\n' > "$A/.pi/agent/settings.json"
printf '{\n  "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo user-claude-hook"}]}]}\n}\n' > "$A/.claude/settings.json"
printf '{\n  "user-group": {"Stop": [{"hooks": [{"type": "command", "command": "echo user-agy-hook"}]}]}\n}\n' > "$A/.gemini/config/hooks.json"
cp "$A/.claude/skills/mine/SKILL.md" "$T/mine.orig"
run "$A" --context "$A/AGENTS.md" --hooks pi,claude,agy > "$T/a1.log" 2>&1 || { bad "first run exited $? ($(tail -1 "$T/a1.log"))"; }
snap "$A" > "$T/a1.snap"
run "$A" --hooks pi,claude,agy > "$T/a2.log" 2>&1 || bad "second run exited $?"
snap "$A" > "$T/a2.snap"
if diff -q "$T/a1.snap" "$T/a2.snap" >/dev/null; then ok "second run changes nothing in HOME (including --hooks)"
else bad "second run drifted:"; diff "$T/a1.snap" "$T/a2.snap" | head -20; fi
n=$(find "$ROOT/own" -mindepth 2 -maxdepth 2 -name SKILL.md | wc -l)
[ "$(find "$A/.claude/skills" -maxdepth 1 -type l -lname "$ROOT/own/*" | wc -l)" -eq "$n" ] && ok "all $n own/ skills linked" || bad "own/ links != $n"
cmp -s "$T/mine.orig" "$A/.claude/skills/mine/SKILL.md" && [ ! -L "$A/.claude/skills/mine" ] && ok "user's own skill untouched" || bad "user's own skill changed"
head -2 "$A/AGENTS.md" | cmp -s - <(printf '# my rules\nprivate line kept\n') && ok "private context lines kept" || bad "private context lines changed"
grep -q '<!-- principles:start' "$A/AGENTS.md" && ok "principles block written" || bad "no principles block in context file"
[ -L "$A/.local/bin/skills-maintain" ] && "$A/.local/bin/skills-maintain" --help >/dev/null && ok "skills-maintain CLI linked and runnable" || bad "skills-maintain CLI missing or broken"
[ -L "$A/.local/bin/worker-dispatch" ] && "$A/.local/bin/worker-dispatch" --help >/dev/null && ok "worker-dispatch CLI linked and runnable" || bad "worker-dispatch CLI missing or broken"
[ -L "$A/.local/bin/skills-handoff" ] && [ "$(readlink "$A/.local/bin/skills-handoff")" = "$ROOT/tools/handoff/handoff.py" ] && "$A/.local/bin/skills-handoff" --help >/dev/null && ok "skills-handoff CLI linked and runnable" || bad "skills-handoff CLI missing or broken"
[ ! -e "$A/.local/bin/optchat-mem" ] && [ ! -L "$A/.local/bin/optchat-mem" ] && ok "host-specific optchat-mem skipped on fresh HOME" || bad "optchat-mem leaked into fresh HOME"
python3 - "$A/.config/skills/policy.json" "$A/.pi/agent/settings.json" "$A/.claude/settings.json" "$A/.gemini/config/hooks.json" <<'PY' && ok "hooks + policy.json wired non-destructively" || bad "hooks wiring broken or clobbered user settings"
import json, sys
policy = json.load(open(sys.argv[1]))
pi = json.load(open(sys.argv[2]))
claude = json.load(open(sys.argv[3]))
agy = json.load(open(sys.argv[4]))
ok = (
    policy.get("mode") == "observe"
    and pi.get("theme") == "dark"
    and "/opt/other-skill" in pi.get("skills", [])
    and any("pi-policy.ts" in e for e in pi.get("extensions", []))
    and any("user-claude-hook" in json.dumps(e) for e in claude.get("hooks", {}).get("PreToolUse", []))
    and any("claude-policy pre-tool" in json.dumps(e) for e in claude.get("hooks", {}).get("PreToolUse", []))
    and "user-group" in agy
    and "skills-policy" in agy
    and any("agy-policy pre-tool" in json.dumps(e) for e in agy["skills-policy"].get("PreToolUse", []))
)
sys.exit(0 if ok else 1)
PY

# --- B: custom policy.json is never overwritten on rerun
printf '{"mode": "enforce", "custom_flag": true}\n' > "$A/.config/skills/policy.json"
run "$A" --hooks pi > "$T/a3.log" 2>&1 || bad "third run exited $?"
grep -q '"custom_flag": true' "$A/.config/skills/policy.json" && ok "existing policy.json preserved" || bad "existing policy.json clobbered"

# --- B2: context sync rebases both local references/ and sibling ../<skill>/references/ links
CTX="$A/AGENTS.md"
run "$A" --context "$CTX" > "$T/ctx.log" 2>&1 || bad "context sync exited $?"
python3 - "$CTX" "$ROOT" <<'PY' && ok "context links rebased to existing absolute paths" || bad "context link rebase broken"
import os, re, sys
txt = open(sys.argv[1]).read()
root = sys.argv[2]
assert "](../" not in txt and "](references/" not in txt, "unrebased relative link left in context"
links = re.findall(r"\]\((/[^)\s]+)\)", txt)
assert any(p.endswith("/own/experiment/references/gauge.md") for p in links), f"missing gauge link: {links}"
assert all(os.path.exists(p) for p in links), f"broken rebased link: {[p for p in links if not os.path.exists(p)]}"
PY

# --- C: a locally edited copy of one of our skills is a collision, left alone (exit 3)
B="$T/b"; mkdir -p "$B/.claude/skills"
cp -r "$ROOT/own/design" "$B/.claude/skills/design"; echo "my local edit" >> "$B/.claude/skills/design/SKILL.md"
before="$(snap "$B/.claude/skills/design")"
set +e; run "$B" > "$T/b.log" 2>&1; rc=$?; set -e
[ "$rc" -eq 3 ] && grep -q "COLLISION design" "$T/b.log" && ok "edited copy reported as collision (exit 3)" || bad "edited copy: exit $rc, no collision line"
[ "$before" = "$(snap "$B/.claude/skills/design")" ] && ok "edited copy byte-identical" || bad "edited copy was changed"

[ "$fail" -eq 0 ] && echo "install: all checks pass" || { echo "install: see FAIL lines"; exit 1; }
