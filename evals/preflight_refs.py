"""Portable replay preflight using the repository's normal reference checker."""
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path.cwd() / "tools/refcheck"))
import refcheck

resolve = refcheck.resolves


def portable_resolves(token, source, tree, root):
    # Install targets and host paths in unrelated docs are not inputs to a replay.
    # Keep checking every relative path, and all paths in skill text/references.
    if token.startswith(("~", "/")) and not re.fullmatch(r"own/[^/]+/(SKILL\.md|references/.*)", source):
        if not Path(os.path.expanduser(token)).resolve().is_relative_to(root):
            return True
    return resolve(token, source, tree, root)


if __name__ == "__main__":
    refcheck.resolves = portable_resolves
    # --all also checks skill graph and reachability on a clean HEAD.
    # Normal staged refcheck still detects references to removed paths.
    sys.exit(refcheck.main(["--all"]) or refcheck.main([]))
