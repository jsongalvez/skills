#!/usr/bin/env bash
# install.sh contract test, in a throwaway HOME (design: ~/Work/tries/formalize-skills/design.md, Stage 2):
#   idempotent    a second run leaves every file, link and byte in HOME as the first left them;
#   non-clobbering a user's own skill, a locally edited copy of one of ours, private lines in a context
#                 file outside the markers and unrelated pi settings survive byte for byte.
# Never touches the network (--relink-only) or the real HOME. Run: bash tools/test_install.sh (exit 1 = broken).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
fail=0
bad() { echo "FAIL $*"; fail=1; }
ok() { echo "ok   $*"; }
snap() { (cd "$1" && find . -printf '%p %y %l\n' | sort && find . -type f -print0 | sort -z | xargs -0 -r sha256sum); }
run() { env -i PATH="$PATH" HOME="$1" bash "$ROOT/install.sh" --relink-only "${@:2}"; }

# --- A: clean HOME with a user's own things beside ours
A="$T/a"; mkdir -p "$A/.claude/skills/mine" "$A/.pi/agent"
printf -- '---\nname: mine\ndescription: mine\n---\nmy own skill\n' > "$A/.claude/skills/mine/SKILL.md"
printf '# my rules\nprivate line kept\n' > "$A/AGENTS.md"
printf '{\n  "theme": "dark",\n  "skills": ["/opt/other-skill"]\n}\n' > "$A/.pi/agent/settings.json"
cp "$A/.claude/skills/mine/SKILL.md" "$T/mine.orig"
run "$A" --context "$A/AGENTS.md" > "$T/a1.log" 2>&1 || { bad "first run exited $? ($(tail -1 "$T/a1.log"))"; }
snap "$A" > "$T/a1.snap"
run "$A" > "$T/a2.log" 2>&1 || bad "second run exited $?"
snap "$A" > "$T/a2.snap"
if diff -q "$T/a1.snap" "$T/a2.snap" >/dev/null; then ok "second run changes nothing in HOME"
else bad "second run drifted:"; diff "$T/a1.snap" "$T/a2.snap" | head -20; fi
n=$(find "$ROOT/own" -mindepth 2 -maxdepth 2 -name SKILL.md | wc -l)
[ "$(find "$A/.claude/skills" -maxdepth 1 -type l -lname "$ROOT/own/*" | wc -l)" -eq "$n" ] && ok "all $n own/ skills linked" || bad "own/ links != $n"
cmp -s "$T/mine.orig" "$A/.claude/skills/mine/SKILL.md" && [ ! -L "$A/.claude/skills/mine" ] && ok "user's own skill untouched" || bad "user's own skill changed"
head -2 "$A/AGENTS.md" | cmp -s - <(printf '# my rules\nprivate line kept\n') && ok "private context lines kept" || bad "private context lines changed"
grep -q '<!-- principles:start' "$A/AGENTS.md" && ok "principles block written" || bad "no principles block in context file"
[ -L "$A/.local/bin/skills-maintain" ] && "$A/.local/bin/skills-maintain" --help >/dev/null && ok "skills-maintain CLI linked and runnable" || bad "skills-maintain CLI missing or broken"
[ -L "$A/.local/bin/worker-dispatch" ] && "$A/.local/bin/worker-dispatch" --help >/dev/null && ok "worker-dispatch CLI linked and runnable" || bad "worker-dispatch CLI missing or broken"
[ ! -e "$A/.local/bin/optchat-mem" ] && [ ! -L "$A/.local/bin/optchat-mem" ] && ok "host-specific optchat-mem skipped on fresh HOME" || bad "optchat-mem leaked into fresh HOME"
python3 - "$A/.pi/agent/settings.json" <<'PY' && ok "unrelated pi settings kept" || bad "pi settings lost the user's entries"
import json, sys
s = json.load(open(sys.argv[1]))
sys.exit(0 if s.get("theme") == "dark" and "/opt/other-skill" in s.get("skills", []) else 1)
PY

# --- B: a locally edited copy of one of our skills is a collision, left alone (exit 3)
B="$T/b"; mkdir -p "$B/.claude/skills"
cp -r "$ROOT/own/pathfinder" "$B/.claude/skills/pathfinder"; echo "my local edit" >> "$B/.claude/skills/pathfinder/SKILL.md"
before="$(snap "$B/.claude/skills/pathfinder")"
set +e; run "$B" > "$T/b.log" 2>&1; rc=$?; set -e
[ "$rc" -eq 3 ] && grep -q "COLLISION pathfinder" "$T/b.log" && ok "edited copy reported as collision (exit 3)" || bad "edited copy: exit $rc, no collision line"
[ "$before" = "$(snap "$B/.claude/skills/pathfinder")" ] && ok "edited copy byte-identical" || bad "edited copy was changed"

[ "$fail" -eq 0 ] && echo "install: all checks pass" || { echo "install: see FAIL lines"; exit 1; }
