#!/usr/bin/env python3
"""skills-handoff: portable cross-harness I-PASS handoff checkpoints.

Subcommands:
  create   write an I-PASS checkpoint (State, Action List, Traps & Contingencies,
           Receiver Startup Check). Inside Antigravity (ANTIGRAVITY_LS_ADDRESS +
           ANTIGRAVITY_CSRF_TOKEN set) it also spawns the successor conversation through
           ConversationService/CreateConversation and tags the old one "handed-off".
           Elsewhere (or with --no-spawn) it leaves an unclaimed checkpoint that the next
           session in the same repo picks up.
  pickup   atomically claim the unclaimed checkpoint for a repo (run from SessionStart).
  status   show the handoff slot, latest archived checkpoint, and loop depth for a repo.

Paths:
  root     $SKILLS_HANDOFF_DIR, else $XDG_STATE_HOME/skills/handoffs (~/.local/state).
  active   <root>/<repo_key>.md, or <repo>/.agent/handoff/latest.md with --local.
  archive  <root>/archive/<handoff_id>-<repo_key>.md

Policy ($SKILLS_POLICY_CONFIG or ~/.config/skills/policy.json, key "handoff"):
  default_model (pro), max_depth (3), archive_old (false).

Stdlib only; Python 3.10+.
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
DEFAULT_TITLE = "Session handoff"
DEFAULT_MODEL = "pro"
DEFAULT_MAX_DEPTH = 3
HTTP_TIMEOUT_S = 30
SERVICE = "product.v1.ConversationService"

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_DEPTH = 2

FIELD_ORDER = (
    "schema_version",
    "handoff_id",
    "status",
    "created_at",
    "repo_root",
    "repo_key",
    "title",
    "depth",
    "max_depth",
    "parent_conversation_id",
    "child_conversation_id",
    "source_harness",
    "claimed_at",
    "artifacts",
)
SECTIONS = (
    ("state", "State"),
    ("actions", "Action List"),
    ("traps", "Traps & Contingencies"),
    ("startup_check", "Receiver Startup Check"),
)
INT_RE = re.compile(r"^-?\d+$")
PLAIN_RE = re.compile(r"^[A-Za-z0-9_./@+=,-][A-Za-z0-9 _./@+=,:-]*$")


class HandoffError(Exception):
    def __init__(self, message: str, code: int = EXIT_FAILED, *, definite_not_created: bool = True):
        super().__init__(message)
        self.code = code
        self.definite_not_created = definite_not_created


# --------------------------------------------------------------------------- paths

def handoff_root() -> str:
    explicit = os.environ.get("SKILLS_HANDOFF_DIR", "")
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    state = os.environ.get("XDG_STATE_HOME", "") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(state, "skills", "handoffs")


def archive_dir() -> str:
    return os.path.join(handoff_root(), "archive")


def resolve_repo_root(cwd: str) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return os.path.realpath(cwd)
    top = proc.stdout.strip()
    if proc.returncode == 0 and top:
        return os.path.realpath(top)
    return os.path.realpath(cwd)


def repo_key(repo_root: str) -> str:
    base = os.path.basename(repo_root.rstrip("/")).lower()
    slug = re.sub(r"[^a-z0-9._-]", "-", base)[:32] or "dir"
    sha12 = hashlib.sha256(repo_root.encode("utf-8")).hexdigest()[:12]
    return f"{slug}-{sha12}"


def active_path(repo_root: str) -> str:
    return os.path.join(handoff_root(), f"{repo_key(repo_root)}.md")


def local_path(repo_root: str) -> str:
    return os.path.join(repo_root, ".agent", "handoff", "latest.md")


def archive_path(handoff_id: str, key: str) -> str:
    return os.path.join(archive_dir(), f"{handoff_id}-{key}.md")


# --------------------------------------------------------------------------- config

def load_policy() -> dict[str, Any]:
    path = os.environ.get("SKILLS_POLICY_CONFIG", "") or os.path.join(
        os.path.expanduser("~"), ".config", "skills", "policy.json"
    )
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    section = data.get("handoff", {})
    return section if isinstance(section, dict) else {}


def positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 1 else None
    if isinstance(value, str) and INT_RE.match(value.strip()):
        n = int(value.strip())
        return n if n >= 1 else None
    return None


# --------------------------------------------------------------------------- format

def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_handoff_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(4)


def encode_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return json.dumps(str(value).lower())
    if isinstance(value, int):
        return str(value)
    text = "" if value is None else str(value)
    if text and PLAIN_RE.match(text) and not INT_RE.match(text) and text == text.strip():
        return text
    return json.dumps(text, ensure_ascii=False)


def decode_scalar(raw: str) -> Any:
    raw = raw.strip()
    if raw.startswith('"'):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    if INT_RE.match(raw):
        return int(raw)
    return raw


def render(meta: dict[str, Any], sections: dict[str, str]) -> str:
    lines = ["---"]
    for key in FIELD_ORDER:
        lines.append(f"{key}: {encode_scalar(meta.get(key, ''))}")
    lines.append("---")
    lines.append("")
    lines.append(f"# Handoff: {meta.get('title', DEFAULT_TITLE)}")
    for key, heading in SECTIONS:
        body = (sections.get(key) or "").strip() or "(none given)"
        lines.extend(["", f"## {heading}", body])
    return "\n".join(lines) + "\n"


def parse(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 3)
    if end < 0:
        return {}, text
    meta: dict[str, Any] = {}
    for line in text[4:end].splitlines():
        if ":" not in line:
            continue
        key, _, raw = line.partition(":")
        meta[key.strip()] = decode_scalar(raw)
    return meta, text[end + 5:]


def read_checkpoint(path: str) -> tuple[dict[str, Any], str] | None:
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError, UnicodeDecodeError):
        return None
    meta, body = parse(text)
    return (meta, body) if meta else None


def atomic_write(path: str, text: str) -> None:
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".handoff-", suffix=".tmp", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def render_frontmatter(meta: dict[str, Any]) -> str:
    head = ["---"] + [f"{k}: {encode_scalar(meta.get(k, ''))}" for k in FIELD_ORDER] + ["---"]
    return "\n".join(head)


def update_checkpoint(path: str, **changes: Any) -> dict[str, Any]:
    found = read_checkpoint(path)
    if found is None:
        raise HandoffError(f"checkpoint vanished: {path}. Fix: rerun the command.")
    meta, body = found
    meta.update(changes)
    atomic_write(path, render_frontmatter(meta) + "\n" + body)
    return meta


# --------------------------------------------------------------------------- depth

def archive_entries() -> list[str]:
    d = archive_dir()
    try:
        names = sorted(os.listdir(d))
    except (FileNotFoundError, NotADirectoryError):
        return []
    return [os.path.join(d, n) for n in names if n.endswith(".md") and not n.startswith(".")]


def chain_path(key: str) -> str:
    return os.path.join(handoff_root(), f".chain-{key}.json")


def read_chain_depth(key: str) -> int:
    if not key:
        return 0
    try:
        with open(chain_path(key), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0
    return positive_int(data.get("depth")) or 0


def write_chain_depth(key: str, depth: int, handoff_id: str) -> None:
    if not key or depth < 1:
        return
    payload = {"repo_key": key, "depth": depth, "handoff_id": handoff_id, "updated_at": now_iso()}
    atomic_write(chain_path(key), json.dumps(payload, indent=2) + "\n")


def clear_chain_depth(key: str) -> None:
    if not key:
        return
    try:
        os.unlink(chain_path(key))
    except FileNotFoundError:
        return


def inferred_prev_depth(key: str = "") -> int:
    prev = positive_int(os.environ.get("SKILLS_HANDOFF_DEPTH", "")) or 0
    conv = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "")
    if conv:
        for path in archive_entries():
            found = read_checkpoint(path)
            if found is None:
                continue
            meta = found[0]
            if str(meta.get("child_conversation_id", "")) == conv:
                prev = max(prev, positive_int(meta.get("depth")) or 0)
    elif key:
        prev = max(prev, read_chain_depth(key))
    return prev


def resolve_depths(args: argparse.Namespace, policy: dict[str, Any], key: str = "") -> tuple[int, int]:
    if args.depth is not None:
        if args.depth < 1:
            raise HandoffError(f"--depth must be >= 1 (got {args.depth}). Fix: pass a positive depth.")
        next_depth = args.depth
    else:
        next_depth = inferred_prev_depth(key) + 1
    if args.max_depth is not None and args.max_depth < 1:
        raise HandoffError(f"--max-depth must be >= 1 (got {args.max_depth}). Fix: pass a positive limit.")
    max_depth = args.max_depth or positive_int(policy.get("max_depth")) or DEFAULT_MAX_DEPTH
    if next_depth > max_depth:
        raise HandoffError(
            f"loop-depth limit exceeded (depth {next_depth} > max_depth {max_depth}). "
            "Fix: stop auto-chaining and start a fresh user-steered session, or pass --max-depth explicitly.",
            EXIT_DEPTH,
        )
    return next_depth, max_depth


# --------------------------------------------------------------------------- antigravity

def antigravity_available() -> bool:
    return bool(os.environ.get("ANTIGRAVITY_LS_ADDRESS")) and bool(os.environ.get("ANTIGRAVITY_CSRF_TOKEN"))


def service_url(method: str) -> str:
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").rstrip("/")
    if not re.match(r"^https?://", addr):
        addr = "http://" + addr
    return f"{addr}/{SERVICE}/{method}"


def service_headers(redact: bool = False) -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Connect-Protocol-Version": "1",
        "x-antigravity-csrf-token": "<redacted>" if redact else os.environ.get("ANTIGRAVITY_CSRF_TOKEN", ""),
    }


def call_service(method: str, payload: dict[str, Any]) -> dict[str, Any]:
    req = urllib.request.Request(
        service_url(method),
        data=json.dumps(payload).encode("utf-8"),
        headers=service_headers(),
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise HandoffError(f"{method} returned HTTP {exc.code}: {detail}", definite_not_created=True) from exc
    except urllib.error.URLError as exc:
        refused = isinstance(exc.reason, ConnectionRefusedError)
        raise HandoffError(f"{method} request failed: {exc}", definite_not_created=refused) from exc
    except OSError as exc:
        refused = isinstance(exc, ConnectionRefusedError)
        raise HandoffError(f"{method} request failed: {exc}", definite_not_created=refused) from exc
    try:
        data = json.loads(raw.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HandoffError(f"{method} returned non-JSON body", definite_not_created=False) from exc
    if not isinstance(data, dict):
        raise HandoffError(f"{method} returned a non-object JSON body", definite_not_created=False)
    return data


def detect_harness() -> str:
    env = os.environ
    if env.get("ANTIGRAVITY_LS_ADDRESS") or env.get("ANTIGRAVITY_CONVERSATION_ID"):
        return "agy"
    if env.get("CLAUDECODE") or env.get("CLAUDE_CODE_ENTRYPOINT"):
        return "claude"
    if any(k.startswith("PI_") for k in env):
        return "pi"
    return "cli"


def first_line(text: str, limit: int = 200) -> str:
    for line in (text or "").splitlines():
        line = line.strip().lstrip("-* ").strip()
        if line:
            return line[:limit]
    return "(none given)"


def successor_prompt(meta: dict[str, Any], sections: dict[str, str], path: str) -> str:
    return "\n".join(
        [
            f"Handoff: {meta['title']}",
            f"State: {first_line(sections.get('state', ''))}",
            f"Next: {first_line(sections.get('actions', ''))}",
            f"Checkpoint: {path}",
            "Read that checkpoint file first and run its Receiver Startup Check before acting.",
            f"Handoff depth: {meta['depth']}/{meta['max_depth']}",
        ]
    )


def dedupe(items: list[str]) -> list[str]:
    out: list[str] = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


# --------------------------------------------------------------------------- create

def artifact_manifest(root, links, body):
    """Resolve against the receiver's repo root, never the sender's current directory.

    Declare links as --artifact PATH or artifacts: [{path, status?}] in --from-json.
    Local inline links and single-line Markdown reference destinations also name
    artifacts. Use explicit paths for more complex Markdown. Expected status is
    compared to a JSON object or Markdown frontmatter, never guessed from narrative.
    Pin all bytes so later edits require a fresh handoff.
    """
    if not isinstance(links, list):
        raise HandoffError("artifacts must be a list of paths or {path, status} objects")
    links = list(links)
    destinations = [match.strip() for match in re.findall(r"\]\(([^)\n]*)\)", body)]
    for definition in re.findall(r"^ {0,3}\[(?!\^)[^]\r\n]+\]:([^\r\n]*)", body, re.M):
        match = re.match(r"^(?:<([^<>]+)>|([^<>\s]+))(?:[ \t]|$)", definition.strip())
        if not match:
            raise HandoffError("unresolved artifact reference destination. Use a single-line reference or --artifact.")
        destinations.append(match[1] or match[2])
    links.extend(name.partition("#")[0] for name in destinations
                 if not name.startswith(("https://", "http://", "#")))
    resolved = {}
    for link in links:
        item = {"path": link} if isinstance(link, str) else link
        if not isinstance(item, dict) or set(item) not in ({"path"}, {"path", "status"}):
            raise HandoffError("invalid artifact: expected path and optional status")
        name = item["path"]
        if not isinstance(name, str) or not name.strip() or name != name.strip():
            raise HandoffError("unresolved artifact path")
        try:
            path = Path(root, name)
            if not path.is_absolute() or ".." in path.parts or path.resolve(strict=True) != path:
                raise ValueError("use a canonical path without links")
            rel = str(path.relative_to(root))
            if not path.is_file():
                raise ValueError("not a regular file")
            raw = path.read_bytes()
            if "status" in item:
                status = item["status"]
                doc = raw.decode("utf-8")
                record = json.loads(doc) if path.suffix == ".json" else parse(doc)[0]
                if (not isinstance(status, str) or not status.strip() or
                        not isinstance(record, dict) or record.get("status") != status):
                    raise ValueError("live status mismatch")
            resolved[rel] = hashlib.sha256(raw).hexdigest()
        except (ValueError, OSError, RuntimeError) as exc:
            raise HandoffError(f"artifact {name}: {exc}. Fix: refresh from the live repo.") from exc
    return json.dumps(resolved, sort_keys=True)


def verify_artifacts(meta, body, key):
    root = meta.get("repo_root")
    if not isinstance(root, str) or repo_key(root) != key or meta.get("repo_key") != key:
        raise HandoffError("handoff repo mismatch. Fix: create the checkpoint in this repo.")
    try:
        pinned = json.loads(meta.get("artifacts", "{}"))
        if not isinstance(pinned, dict):
            raise ValueError
    except (TypeError, ValueError) as exc:
        raise HandoffError("invalid artifact manifest") from exc
    if artifact_manifest(root, list(pinned), body) != json.dumps(pinned, sort_keys=True):
        raise HandoffError("artifact changed. Fix: verify live state and create a fresh handoff.")



def load_sections(args: argparse.Namespace) -> tuple[str, dict[str, str], list]:
    data: dict[str, Any] = {}
    if args.from_json:
        try:
            if args.from_json == "-":
                data = json.load(sys.stdin)
            else:
                with open(args.from_json, encoding="utf-8") as fh:
                    data = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise HandoffError(f"cannot read --from-json {args.from_json}: {exc}. Fix: pass a JSON object file.") from exc
        if not isinstance(data, dict):
            raise HandoffError("--from-json must hold a JSON object. Fix: use keys title/state/actions/traps/startup_check.")
    title = args.title or str(data.get("title") or "") or DEFAULT_TITLE
    sections = {}
    for key, _ in SECTIONS:
        cli_value = getattr(args, key)
        sections[key] = cli_value if cli_value is not None else str(data.get(key) or "")
    links = data.get("artifacts", [])
    if not isinstance(links, list):
        raise HandoffError("artifacts must be a list")
    return title.strip() or DEFAULT_TITLE, sections, links + args.artifact


def cmd_create(args: argparse.Namespace) -> int:
    policy = load_policy()
    root = resolve_repo_root(args.cwd)
    key = repo_key(root)
    next_depth, max_depth = resolve_depths(args, policy, key)
    title, sections, links = load_sections(args)
    spawn = not args.no_spawn and antigravity_available()
    model = args.model or str(policy.get("default_model") or "") or DEFAULT_MODEL
    archive_old = bool(args.archive_old or policy.get("archive_old") is True)
    parent = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "")
    meta: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "handoff_id": new_handoff_id(),
        "status": "spawned" if spawn else "unclaimed",
        "created_at": now_iso(),
        "repo_root": root,
        "repo_key": key,
        "title": title,
        "depth": next_depth,
        "max_depth": max_depth,
        "parent_conversation_id": parent,
        "child_conversation_id": "",
        "source_harness": detect_harness(),
        "claimed_at": "",
    }
    if spawn:
        target = archive_path(meta["handoff_id"], key)
    else:
        target = local_path(root) if args.local else active_path(root)
    meta["artifacts"] = artifact_manifest(root, links, render(meta, sections))
    checkpoint = render(meta, sections)

    payload: dict[str, Any] | None = None
    if spawn:
        payload = {}
        project = os.environ.get("ANTIGRAVITY_PROJECT_ID", "")
        if project:
            payload["projectId"] = project
        payload["title"] = title
        payload["model"] = model
        payload["tags"] = dedupe(["handoff", f"handoff-depth:{next_depth}", *(args.tag or [])])
        payload["prompt"] = [{"text": successor_prompt(meta, sections, target)}]

    if args.dry_run:
        plan: dict[str, Any] = {
            "dry_run": True,
            "mode": "spawn" if spawn else "file",
            "checkpoint_path": target,
            "depth": next_depth,
            "max_depth": max_depth,
            "checkpoint": checkpoint,
        }
        if spawn:
            plan["request"] = {
                "url": service_url("CreateConversation"),
                "headers": service_headers(redact=True),
                "payload": payload,
            }
            if parent:
                plan["old_conversation"] = {
                    "conversationId": parent,
                    "add_tag": "handed-off",
                    "archived": archive_old,
                }
        if args.json:
            print(json.dumps(plan, indent=2))
        else:
            print(f"dry run: would write {target} (mode {plan['mode']}, depth {next_depth}/{max_depth})")
            if spawn:
                print(json.dumps(plan["request"], indent=2))
            print(checkpoint, end="")
        return EXIT_OK

    if not spawn:
        if os.path.exists(target):
            prev = read_checkpoint(target)
            if prev and prev[0].get("status") == "unclaimed":
                print(f"skills-handoff: replacing unclaimed checkpoint {target}", file=sys.stderr)
        atomic_write(target, checkpoint)
        if args.depth == 1:
            clear_chain_depth(key)
        result = {"mode": "file", "checkpoint_path": target, "status": "unclaimed",
                  "depth": next_depth, "max_depth": max_depth}
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(target)
            print("Checkpoint saved; the next session in this repo picks it up (skills-handoff pickup).")
        return EXIT_OK

    atomic_write(target, checkpoint)
    try:
        resp = call_service("CreateConversation", payload or {})
    except HandoffError as exc:
        if exc.definite_not_created:
            try:
                os.unlink(target)
            except FileNotFoundError:
                pass
            raise HandoffError(
                f"{exc}. Fix: check that Antigravity is running and ANTIGRAVITY_LS_ADDRESS/ANTIGRAVITY_CSRF_TOKEN "
                "are current, or rerun with --no-spawn to leave a file checkpoint."
            ) from exc
        raise HandoffError(
            f"{exc}. Kept checkpoint at {target} in case the successor conversation was created. "
            "Fix: check active conversations before retrying, or rerun with --no-spawn.",
            definite_not_created=False,
        ) from exc
    conv = resp.get("conversation")
    child = str(conv.get("id") or "") if isinstance(conv, dict) else ""
    if not child:
        raise HandoffError(
            f"CreateConversation response had no conversation.id. Kept checkpoint at {target} in case "
            "the successor conversation was created. Fix: check active conversations or rerun with --no-spawn.",
            definite_not_created=False,
        )
    update_checkpoint(target, child_conversation_id=child)

    warnings: list[str] = []
    if parent:
        try:
            got = call_service("GetConversation", {"conversationId": parent})
            holder = got.get("conversation") if isinstance(got.get("conversation"), dict) else got
            ann = holder.get("annotations") if isinstance(holder, dict) else None
            tags = ann.get("tags") if isinstance(ann, dict) else None
            existing = [str(t) for t in tags] if isinstance(tags, list) else []
            annotations: dict[str, Any] = {"tags": dedupe([*existing, "handed-off"])}
            if archive_old:
                annotations["archived"] = True
            update: dict[str, Any] = {
                "conversationId": parent,
                "annotations": annotations,
            }
            call_service("UpdateConversation", update)
        except HandoffError as exc:
            warnings.append(f"old conversation not tagged: {exc}")

    result = {
        "mode": "spawn",
        "conversation_uri": f"conversation://{child}",
        "child_conversation_id": child,
        "checkpoint_path": target,
        "status": "spawned",
        "depth": next_depth,
        "max_depth": max_depth,
        "model": model,
        "warnings": warnings,
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"conversation://{child}")
        print(target)
        for w in warnings:
            print(f"warning: {w}", file=sys.stderr)
    return EXIT_OK


# --------------------------------------------------------------------------- pickup

def candidate_paths(root: str) -> list[str]:
    return [local_path(root), active_path(root)]


def find_unclaimed(root: str) -> tuple[str, dict[str, Any]] | None:
    for path in candidate_paths(root):
        found = read_checkpoint(path)
        if found and found[0].get("status") == "unclaimed":
            verify_artifacts(*found, repo_key(root))
            return path, found[0]
    return None


def unique_archive_path(handoff_id: str, key: str) -> str:
    dst = archive_path(handoff_id, key)
    if not os.path.exists(dst):
        return dst
    return archive_path(f"{handoff_id}-{secrets.token_hex(3)}", key)


def claim_unclaimed(src: str, key: str) -> tuple[str, dict[str, Any]] | None:
    """Atomically claim src on its own filesystem, then write claimed archive copy with rollback on error."""
    staged = f"{src}.claiming-{os.getpid()}-{secrets.token_hex(4)}"
    try:
        os.replace(src, staged)
    except FileNotFoundError:
        return None
    try:
        found = read_checkpoint(staged)
        if found is None or found[0].get("status") != "unclaimed":
            if not os.path.exists(src):
                os.replace(staged, src)
            else:
                os.unlink(staged)
            return None
        meta, body = found
        verify_artifacts(meta, body, key)
        hid = str(meta.get("handoff_id") or new_handoff_id())
        actual_key = str(meta.get("repo_key") or key)
        meta["status"] = "claimed"
        meta["claimed_at"] = now_iso()
        dst = unique_archive_path(hid, actual_key)
        atomic_write(dst, render_frontmatter(meta) + "\n" + body)
        os.unlink(staged)
        return dst, meta
    except (OSError, ValueError, HandoffError):
        if os.path.exists(staged) and not os.path.exists(src):
            try:
                os.replace(staged, src)
            except OSError:
                pass
        raise


def pointer_line(meta: dict[str, Any], path: str) -> str:
    return (
        f"[skills-handoff] Unclaimed handoff (depth {meta.get('depth', '?')}/{meta.get('max_depth', '?')}): "
        f"\"{meta.get('title', DEFAULT_TITLE)}\" \u2014 read {path} and run its Receiver Startup Check before acting."
    )


def cmd_pickup(args: argparse.Namespace) -> int:
    root = resolve_repo_root(args.cwd)
    key = repo_key(root)
    if args.peek:
        found = find_unclaimed(root)
        if found is None:
            if args.json:
                print("{}")
            return EXIT_OK
        src, meta = found
        if args.json:
            print(json.dumps({"peek": True, "path": src, **meta}, indent=2))
        else:
            print(pointer_line(meta, src))
        return EXIT_OK
    for src in candidate_paths(root):
        claimed = claim_unclaimed(src, key)
        if claimed is None:
            continue
        dst, meta = claimed
        write_chain_depth(
            str(meta.get("repo_key") or key),
            positive_int(meta.get("depth")) or 1,
            str(meta.get("handoff_id") or ""),
        )
        if args.json:
            print(json.dumps({"claimed": True, "path": dst, "source": src, **meta}, indent=2))
        else:
            print(pointer_line(meta, dst))
        return EXIT_OK
    if args.json:
        print("{}")
    return EXIT_OK


# --------------------------------------------------------------------------- status

def cmd_status(args: argparse.Namespace) -> int:
    root = resolve_repo_root(args.cwd)
    key = repo_key(root)
    found = find_unclaimed(root)
    archived = [p for p in archive_entries() if p.endswith(f"-{key}.md")]
    policy = load_policy()
    info = {
        "repo_root": root,
        "repo_key": key,
        "unclaimed_path": found[0] if found else None,
        "latest_archived": archived[-1] if archived else None,
        "current_depth": inferred_prev_depth(key),
        "max_depth": positive_int(policy.get("max_depth")) or DEFAULT_MAX_DEPTH,
        "antigravity_available": antigravity_available(),
    }
    if args.json:
        print(json.dumps(info, indent=2))
    else:
        for k, v in info.items():
            print(f"{k}: {v}")
    return EXIT_OK


# --------------------------------------------------------------------------- cli

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="skills-handoff",
        description="Portable I-PASS handoff checkpoints across agent harnesses (Antigravity, pi, Claude, plain CLI).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create", help="write a checkpoint and, inside Antigravity, spawn the successor conversation")
    c.add_argument("--cwd", default=".")
    c.add_argument("--title")
    c.add_argument("--artifact", action="append", default=[], help="pin repo file for cold pickup; repeatable")
    c.add_argument("--state")
    c.add_argument("--actions")
    c.add_argument("--traps")
    c.add_argument("--startup-check", dest="startup_check")
    c.add_argument("--from-json", help="JSON object file with title/state/actions/traps/startup_check ('-' = stdin)")
    c.add_argument("--local", action="store_true", help="write <repo>/.agent/handoff/latest.md instead of the state dir")
    c.add_argument("--model", help=f"successor model (default: policy handoff.default_model or {DEFAULT_MODEL})")
    c.add_argument("--tag", action="append", help="extra tag on the successor conversation (repeatable)")
    c.add_argument("--depth", type=int, help="explicit handoff depth for the successor (>= 1)")
    c.add_argument("--max-depth", type=int, help=f"loop-depth limit (default: policy or {DEFAULT_MAX_DEPTH})")
    c.add_argument("--no-spawn", action="store_true", help="file checkpoint only, even inside Antigravity")
    c.add_argument("--archive-old", action="store_true", help="also archive the old conversation")
    c.add_argument("--dry-run", action="store_true", help="print the plan; write nothing, call nothing")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_create)

    k = sub.add_parser("pickup", help="claim the unclaimed checkpoint for this repo (SessionStart)")
    k.add_argument("--cwd", default=".")
    k.add_argument("--peek", action="store_true", help="show without claiming")
    k.add_argument("--json", action="store_true")
    k.set_defaults(func=cmd_pickup)

    s = sub.add_parser("status", help="show handoff slot, archive and depth for this repo")
    s.add_argument("--cwd", default=".")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_status)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except HandoffError as exc:
        print(f"skills-handoff: {exc}", file=sys.stderr)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
