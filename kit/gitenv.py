"""Git environment for a call on a given repository.

During a git hook, git exports repository-local variables (GIT_INDEX_FILE,
GIT_DIR, GIT_WORK_TREE ...) that bind to the hooked repository. A `git -C
<other repo>` call that inherits them reads the hooked repo's index and
reports the other repo's tracked files as untracked (skills 2026-11-18:
`git commit -a` made every Literary-MT-Research catch record "not tracked").
So these variables pass only to calls on the hooked repository itself.
"""
import os
import subprocess
from pathlib import Path

_LOCAL = None


def _local_vars():
    global _LOCAL
    if _LOCAL is None:
        out = subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True,
                             text=True, env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
        _LOCAL = [v for v in out.stdout.split() if v]
    return _LOCAL


def git_env(root):
    """os.environ for `git -C root`, without the hooked repo's local variables when root is another repo."""
    env = dict(os.environ)
    names = [n for n in _local_vars() if n in env]
    if not names:
        return None
    hooked = Path(env["GIT_WORK_TREE"]) if env.get("GIT_WORK_TREE") else Path.cwd()
    if env.get("GIT_DIR"):
        gd = Path(env["GIT_DIR"])
        gd = gd if gd.is_absolute() else Path.cwd() / gd
        if not env.get("GIT_WORK_TREE") and gd.name == ".git":
            hooked = gd.parent
    hooked, target = hooked.resolve(), Path(root).resolve()
    if target == hooked or hooked in target.parents:
        return None
    for n in names:
        env.pop(n, None)
    return env
