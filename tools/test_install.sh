#!/usr/bin/env bash
# install.sh in throwaway homes and a throwaway clone of whatever is on disk now. Never touches the real
# home, this repo's git config, or the network. Run: bash tools/test_install.sh
set -euo pipefail
unset $(git rev-parse --local-env-vars)  # git sets these for hooks; they would redirect the clone's commands
SRC="$(cd "$(dirname "$0")/.." && pwd)"
OLD=0ebb2722b9eb99368d8f023479ba78345bf84ea4  # the last release before the 17 -> 11 skill change
T="$(mktemp -d)"; T="$(cd "$T" && pwd -P)"; trap 'rm -rf "$T"' EXIT
fail=0
ok() { echo "ok   $*"; }
bad() { echo "FAIL $*"; fail=1; }
check() { local what="$1"; shift; if "$@" >/dev/null 2>&1; then ok "$what"; else bad "$what"; fi; }
not() { ! "$@"; }
no_entry() { [ ! -e "$1" ] && [ ! -L "$1" ]; }

# A commit holding the current working tree, without moving any ref or the index of the real repo.
cp "$(git -C "$SRC" rev-parse --absolute-git-dir)/index" "$T/index"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
GIT_INDEX_FILE="$T/index" git -C "$SRC" add -A
NEW="$(git -C "$SRC" commit-tree -m new "$(GIT_INDEX_FILE="$T/index" git -C "$SRC" write-tree)")"
R="$T/repo"
git clone -q --shared --no-checkout "$SRC" "$R" 2>/dev/null
git -C "$R" remote remove origin
at() { git -C "$R" checkout -q --force --detach "$1"; }
run() { local home="$1"; shift; env -i PATH="$PATH" HOME="$home" bash "$R/install.sh" --relink-only "$@"; }
snap() {  # every path under a folder with its link target or content hash
  python3 - "$1" <<'PY'
import hashlib, os, sys
for cur, dirs, files in os.walk(sys.argv[1]):
    for name in sorted(dirs + files):
        p = os.path.join(cur, name)
        what = "-> " + os.readlink(p) if os.path.islink(p) else "dir" if os.path.isdir(p) else hashlib.sha256(open(p, "rb").read()).hexdigest()
        print(os.path.relpath(p, sys.argv[1]), what)
PY
}
at "$NEW"
skills="$(ls "$R/own")"; n="$(wc -w <<<"$skills")"
links_all() {  # the folder's links are exactly the current skills, all alive
  local s; for s in $skills; do [ -f "$1/$s/SKILL.md" ] || return 1; done
  [ "$(find "$1" -maxdepth 1 -type l | wc -l)" -eq "$n" ]
}
no_dead_links() { local d l; for d in "$@"; do for l in "$d"/*; do [ -e "$l" ] || return 1; done; done; }
routes_everything() {  # every link in a context file is absolute and real, and every skill is reachable
  python3 - "$1" "$R/own" $skills <<'PY'
import os, re, sys
text, own, names = open(sys.argv[1], encoding="utf-8").read(), sys.argv[2], sys.argv[3:]
links = [l for l in re.findall(r"\]\(([^)\s]+)\)", text) if "://" not in l]
assert links and all(l.startswith("/") and os.path.exists(l) for l in links), links
missing = [n for n in names if n != "principles" and f"{own}/{n}/SKILL.md" not in links]
assert not missing, missing
PY
}

echo "-- an empty home"
A="$T/a"; mkdir "$A"
check "first run succeeds" run "$A" --context "$A/.claude/CLAUDE.md"
check "all $n skills linked for Claude Code" links_all "$A/.claude/skills"
check "all $n skills linked for other agents" links_all "$A/.agents/skills"
check "the router reaches every skill by absolute path" routes_everything "$A/.claude/CLAUDE.md"
check "no pi settings invented" test ! -e "$A/.pi"
check "no retired command linked" test ! -e "$A/.local/bin/skills-maintain"
check "skills-digest is bundled" test -L "$A/.local/bin/skills-digest" -a -x "$A/.local/bin/skills-digest"
check "skills-check-public is bundled" test -L "$A/.local/bin/skills-check-public" -a -x "$A/.local/bin/skills-check-public"
check "skills-check-public points at the bundled scanner" test "$(readlink "$A/.local/bin/skills-check-public")" = "$R/tools/check_public.py"
check "no bundled worker-dispatch entry" no_entry "$A/.local/bin/worker-dispatch"
snap "$A" > "$T/1"; run "$A" >/dev/null; snap "$A" > "$T/2"
check "a second run changes nothing" cmp "$T/1" "$T/2"

echo "-- the linked commands, from an unrelated project"
mkdir -p "$T/project"; git init -q "$T/project"
from_project() { (cd "$T/project" && env -i PATH="$A/.local/bin:$PATH" HOME="$A" "$@"); }
check "skills-digest" from_project skills-digest
check "skills-digest --help" from_project skills-digest --help
printf 'A clean draft.\n' > "$T/project/draft.md"
check "skills-check-public reads a draft from unrelated CWD" from_project skills-check-public draft.md

echo "-- a home with the user's own things"
B="$T/b"; mkdir -p "$B/.claude/skills/mine" "$B/.local/bin" "$B/.pi/agent"
echo "my own skill" > "$B/.claude/skills/mine/SKILL.md"
printf '# my rules\r\nprivate line\r\n' > "$B/AGENTS.md"; cp "$B/AGENTS.md" "$T/agents.orig"
echo '{"theme": "dark", "skills": ["/opt/other"], "extensions": ["/opt/x.ts"]}' > "$B/.pi/agent/settings.json"
echo "my tool" > "$B/.local/bin/skills-digest"
ln -s /opt/nowhere "$B/.local/bin/their-dead-link"
ln -s "$R/tools/gone.py" "$B/.local/bin/our-dead-link"
set +e; run "$B" --context "$B/AGENTS.md" > "$T/b.log" 2>&1; rc=$?; set -e
check "a taken command name is reported (exit 3)" test "$rc" -eq 3
check "  and left alone" grep -qx "my tool" "$B/.local/bin/skills-digest"
check "own skill untouched" grep -qx "my own skill" "$B/.claude/skills/mine/SKILL.md"
check "context lines kept byte for byte" cmp -n "$(wc -c < "$T/agents.orig")" "$T/agents.orig" "$B/AGENTS.md"
check "pi settings keep the user's entries" python3 -c '
import json, sys; d = json.load(open(sys.argv[1]))
assert d["theme"] == "dark" and "/opt/other" in d["skills"] and d["extensions"] == ["/opt/x.ts"]' "$B/.pi/agent/settings.json"
check "someone else's dead link stays" test -L "$B/.local/bin/their-dead-link"
check "our dead link is removed" test ! -L "$B/.local/bin/our-dead-link"

echo "-- retired and independent worker-dispatch links"
legacy="$T/legacy"; mkdir -p "$legacy/.local/bin"
ln -s "$R/tools/worker-dispatch/worker_dispatch.py" "$legacy/.local/bin/worker-dispatch"
check "legacy link points to a retired target" test -L "$legacy/.local/bin/worker-dispatch" -a ! -e "$legacy/.local/bin/worker-dispatch"
check "relink with retired worker-dispatch succeeds" run "$legacy"
check "legacy worker-dispatch link is removed" no_entry "$legacy/.local/bin/worker-dispatch"

# Capture the link's identity as well as its target, and the live target's identity and bytes.
foreign_snapshot() {
  python3 - "$1" <<'PYLINK'
import hashlib, os, sys
p = sys.argv[1]
def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
print(identity(os.lstat(p)), os.readlink(p))
if os.path.exists(p):
    with open(p, "rb") as f:
        print(identity(os.fstat(f.fileno())), hashlib.sha256(f.read()).hexdigest())
PYLINK
}
same_foreign() {
  local after
  after="$(foreign_snapshot "$1")" && [ "$after" = "$2" ]
}
external="$T/external"; mkdir "$external"
foreign_dead="$T/foreign-dead"; mkdir -p "$foreign_dead/.local/bin"
ln -s "$external/absent" "$foreign_dead/.local/bin/worker-dispatch"
before="$(foreign_snapshot "$foreign_dead/.local/bin/worker-dispatch")"
check "relink with a foreign dead worker-dispatch succeeds" run "$foreign_dead"
check "foreign dead worker-dispatch stays unchanged" same_foreign "$foreign_dead/.local/bin/worker-dispatch" "$before"

# A stand-in executable owned by an independent installer; never launch a real worker.
printf '#!/bin/sh\nprintf "external launcher\\n"\n' > "$external/worker-dispatch"
chmod +x "$external/worker-dispatch"
cp "$external/worker-dispatch" "$T/stub.orig"
install_external() { mkdir -p "$1/.local/bin" && ln -s "$external/worker-dispatch" "$1/.local/bin/worker-dispatch"; }
external_reachable() (
  cd "$T/project"
  cmp "$external/worker-dispatch" "$T/stub.orig" &&
    env -i PATH="$1/.local/bin:$PATH" HOME="$1" bash -c '
      link="$HOME/.local/bin/worker-dispatch"
      [ "$(command -v worker-dispatch)" = "$link" ] &&
      [ "$(readlink "$link")" = "$1" ] &&
      [ "$(worker-dispatch)" = "external launcher" ]
    ' _ "$external/worker-dispatch"
)
for order in skills-first external-first; do
  H="$T/$order"; mkdir "$H"
  if [ "$order" = skills-first ]; then
    check "skills-first install succeeds" run "$H"
    check "skills-first leaves the launcher name available" no_entry "$H/.local/bin/worker-dispatch"
  fi
  check "$order: independent launcher links" install_external "$H"
  before="$(foreign_snapshot "$H/.local/bin/worker-dispatch")"
  check "$order: external launcher reachable before skills relink" external_reachable "$H"
  check "$order: skills relink succeeds with foreign live launcher" run "$H"
  check "$order: foreign live launcher stays unchanged" same_foreign "$H/.local/bin/worker-dispatch" "$before"
  check "$order: external launcher still reachable" external_reachable "$H"
done

echo "-- an edited copy of one of our skills"
C="$T/c"; mkdir -p "$C/.claude/skills"; cp -r "$R/own/design" "$C/.claude/skills/design"
echo "my edit" >> "$C/.claude/skills/design/SKILL.md"; snap "$C/.claude/skills/design" > "$T/1"
set +e; run "$C" > "$T/c.log" 2>&1; rc=$?; set -e
snap "$C/.claude/skills/design" > "$T/2"
check "reported as a collision (exit 3)" test "$rc" -eq 3 -a -n "$(grep 'COLLISION design' "$T/c.log")"
check "  and byte-identical" cmp "$T/1" "$T/2"

echo "-- upgrading from the previous release"
if git -C "$R" cat-file -e "$OLD^{commit}" 2>/dev/null; then
  D="$T/d"; mkdir -p "$D/.pi/agent" "$D/.gemini"
  printf '{"theme": "dark", "skills": ["/opt/other"], "extensions": ["/opt/x.ts", "%s/tools/intake-gate/pi-intake-gate.ts", "%s/tools/plain-guard/pi-egress.ts"]}\n' "$R" "$R" > "$D/.pi/agent/settings.json"
  printf '# my rules\n' > "$D/AGENTS.md"
  at "$OLD"; run "$D" --context "$D/AGENTS.md" --hooks pi > /dev/null
  check "before: the old release installed" test -L "$D/.claude/skills/frame" -a -L "$D/.local/bin/skills-handoff" -a -L "$D/.local/bin/skills-maintain"
  at "$NEW"
  check "upgrade succeeds" run "$D"
  check "exactly the $n current skills remain" links_all "$D/.claude/skills"
  check "no dead links in any folder" no_dead_links "$D/.claude/skills" "$D/.agents/skills" "$D/.local/bin"
  check "retired skills-maintain & skills-handoff links removed" test ! -L "$D/.local/bin/skills-maintain" -a ! -L "$D/.local/bin/skills-handoff"
  check "the context copy is the new router" routes_everything "$D/AGENTS.md"
  check "the user's context line survives" grep -qx "# my rules" "$D/AGENTS.md"
  check "pi settings list the current skills and prune all retired extensions" python3 -c '
import json, os, sys; d, home, names = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3:]
ours = [os.path.basename(s) for s in d["skills"] if not s.startswith("!") and s != "/opt/other"]
assert sorted(ours) == sorted(names) and "/opt/other" in d["skills"], ours
assert d["extensions"] == ["/opt/x.ts"], d["extensions"]' "$D/.pi/agent/settings.json" "$D" $skills
  snap "$D" > "$T/1"; run "$D" >/dev/null; snap "$D" > "$T/2"
  check "a second run changes nothing" cmp "$T/1" "$T/2"
else
  echo "skip upgrade: $OLD is not in this clone's history (shallow clone?)"
fi

echo "-- pulling a newer installer"
P="$T/pull"; git clone -q "$R" "$T/origin" 2>/dev/null
git -C "$T/origin" checkout -q -B main "$NEW"; git clone -q "$T/origin" "$P" 2>/dev/null
echo 'echo "newer installer, args: $*"' > "$T/origin/install.sh"
git -C "$T/origin" commit -qam newer; mkdir "$T/e"
env -i PATH="$PATH" HOME="$T/e" bash "$P/install.sh" --context "$T/e/x.md" > "$T/pull.log" 2>&1 || true
check "the pulled installer is the one that runs" grep -qx "newer installer, args: --context $T/e/x.md" "$T/pull.log"

echo "-- arguments"
check "--help installs nothing" run "$T/none" --help
check "  no home created" test ! -e "$T/none"
check "an unknown option is refused" not run "$T/none" --hooks pi

[ "$fail" -eq 0 ] && echo "install: all checks pass" || { echo "install: see FAIL lines"; exit 1; }
