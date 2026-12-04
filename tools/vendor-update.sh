#!/usr/bin/env bash
# Move vendor/<name> to a new upstream version and keep our local edits.
#
#   tools/vendor-update.sh <name> [ref]   update to ref (default: upstream's default branch)
#   tools/vendor-update.sh <name> --edits print our edits as a diff against the pinned upstream
#
# An update rebuilds the pinned upstream, takes our edits as a patch against
# it, lays the new upstream over vendor/<name> (paths in KEEP stay), applies
# the patch and bumps SHA in UPSTREAM. It never commits: read `git diff`
# first. A hunk that no longer applies is left as a .rej file next to its file.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
name="${1:?usage: vendor-update.sh <name> [ref|--edits]}"
arg="${2:-}"
V="$ROOT/vendor/$name"
[ -f "$V/UPSTREAM" ] || { echo "no $V/UPSTREAM" >&2; exit 1; }
# shellcheck disable=SC1091
. "$V/UPSTREAM"

T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
git clone -q --filter=blob:none "$REPO" "$T/src"

tree() { # sha dest: the upstream paths we vendor, at sha
  rm -rf "$T/wt"; mkdir -p "$T/wt"   # git archive, not a worktree (owner grant G02: no worktrees)
  git -C "$T/src" archive "$1" | tar -x -C "$T/wt"
  local base="$T/wt${SUBDIR:+/$SUBDIR}"
  mkdir -p "$2"
  if [ -z "$PATHS" ]; then
    rsync -a --exclude .git "$base/" "$2/"
  else
    for p in $PATHS; do mkdir -p "$2/$(dirname "$p")"; cp -a "$base/$p" "$2/$p"; done
  fi
  rm -rf "$T/wt"
}

excludes=()
for k in $KEEP; do excludes+=(--exclude "/$k"); done

tree "$SHA" "$T/old"
# KEEP paths are ours: leave them out of old too, or an upstream file with the
# same name (pstack's LICENSE) shows up as a deletion in edits.patch.
for k in $KEEP; do rm -rf "${T:?}/old/$k"; done
mkdir -p "$T/cur"
rsync -a "${excludes[@]}" "$V/" "$T/cur/"
(cd "$T" && git diff --no-index --binary old cur > edits.patch) || true

if [ "$arg" = "--edits" ]; then
  if [ -s "$T/edits.patch" ]; then cat "$T/edits.patch"; else echo "no edits: vendor/$name matches $SHA"; fi
  exit 0
fi

new="$(git -C "$T/src" rev-parse "${arg:-HEAD}^{commit}")"
tree "$new" "$T/new"
rsync -a --delete "${excludes[@]}" "$T/new/" "$V/"
if [ -s "$T/edits.patch" ]; then
  cp "$T/edits.patch" "$T/apply.patch"
  (cd "$ROOT" && git apply -p2 --directory="vendor/$name" --reject --whitespace=nowarn "$T/apply.patch") \
    || echo "!! some edits did not apply: see the .rej files under vendor/$name" >&2
fi
sed -i "s/^SHA=.*/SHA=$new/" "$V/UPSTREAM"

echo "vendor/$name: ${SHA:0:7} -> ${new:0:7}"
git -C "$ROOT" status --short -- "vendor/$name" | head -40
echo "Read 'git diff -- vendor/$name', check VENDOR.md's local changes, then commit."
