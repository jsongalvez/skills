#!/usr/bin/env python3
"""seed-intake: cookie-free seed intake and deduplicated queue (JSONL).

Subcommands:
  add          add URLs (args, files, `-` stdin, or --from-text dumps) to the queue,
               canonicalized and deduplicated by canonical URL.
  ingest-feed  pull entries from a public RSS 2.0 / RSS 1.0 / Atom feed into the queue.
  fetch        resolve pending items: GitHub via `gh api` (if installed) or the public
               REST API; public web pages via a bounded HTTP(S) read; X statuses stay
               `unresolved_auth_boundary` unless --allow-x-oembed opts into the official
               publish.twitter.com oEmbed endpoint. One bad item never stops the batch.
  list         status table, or JSON with --json.
  digest       compact markdown digest for distill / worker-dispatch.

Network rules (G42): no cookies, no browser automation, no third-party scraping proxies,
no environment proxies. Every connection resolves the host and refuses loopback, private,
link-local, CGNAT, multicast, reserved, and metadata addresses at connect time (so
redirects and DNS rebinding are covered), and only http/https schemes are allowed.

The queue path is always caller-supplied. Stdlib only; Python 3.9+; `gh` optional.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import http.client
import ipaddress
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser

USER_AGENT = "seed-intake/1 (stdlib; cookie-free)"
TIMEOUT = 15
FEED_MAX_BYTES = 2 * 1024 * 1024
WEB_MAX_BYTES = 512 * 1024
API_MAX_BYTES = 1024 * 1024
EXCERPT_CHARS = 1500
README_CHARS = 3000
MAX_FILES = 60

KINDS = ("github_repo", "github_gist", "github_issue", "x_status", "rss_feed", "web_url")
STATUSES = ("pending", "fetched", "error", "unresolved_auth_boundary")

TRACKING_PARAMS = {"s", "t", "fbclid", "gclid", "dclid", "msclkid", "igshid", "mc_cid",
                   "mc_eid", "ref_src", "ref_url", "si", "_hsenc", "_hsmi", "yclid"}
X_HOSTS = {"twitter.com", "x.com", "mobile.twitter.com", "mobile.x.com", "m.twitter.com"}
FEED_PATH_RE = re.compile(r"(\.(rss|atom|xml)$|/(feed|rss|atom)(\.xml)?$|/feeds?/)", re.I)
URL_RE = re.compile(r"https?://[^\s<>\"'`\]\[{}|\\^]+", re.I)
TRAILING_PUNCT = ".,;:!?'\">]}*_"


class BlockedURL(ValueError):
    """Raised when a URL or resolved address is not allowed (SSRF guard)."""


# ---------------------------------------------------------------- URL handling

def canonicalize_url(url: str) -> str:
    """Stable dedupe key: lowercase host, no www/tracking/fragment, x.com for twitter."""
    url = url.strip()
    parts = urllib.parse.urlsplit(url)
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower().rstrip(".")
    port = parts.port
    if host.startswith("www."):
        host = host[4:]
    if host in X_HOSTS:
        host = "x.com"
    netloc = host
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        netloc = f"{host}:{port}"
    path = re.sub(r"/{2,}", "/", parts.path or "")
    path = path.rstrip("/")
    query_pairs = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
                   if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS]
    if host == "x.com":
        m = re.match(r"^/([^/]+)/status(?:es)?/(\d+)", path)
        if m:
            path = f"/{m.group(1)}/status/{m.group(2)}"
        query_pairs = []
    if host == "github.com":
        path = re.sub(r"\.git$", "", path)
    query = urllib.parse.urlencode(sorted(query_pairs))
    return urllib.parse.urlunsplit((scheme, netloc, path, query, ""))


def classify(canonical: str) -> str:
    parts = urllib.parse.urlsplit(canonical)
    host = parts.hostname or ""
    segs = [s for s in parts.path.split("/") if s]
    if host == "gist.github.com" and segs:
        return "github_gist"
    if host == "github.com" and len(segs) >= 2:
        if len(segs) >= 4 and segs[2] in ("issues", "pull") and segs[3].isdigit():
            return "github_issue"
        if len(segs) == 2 or segs[2] in ("tree", "blob", "releases", "wiki", "commits"):
            return "github_repo"
    if host == "x.com" and len(segs) >= 3 and segs[1] == "status":
        return "x_status"
    if FEED_PATH_RE.search(parts.path):
        return "rss_feed"
    return "web_url"


def extract_urls(text: str) -> list[tuple[str, str]]:
    """Return (url, note) pairs; note is the line's leftover text (bullets/markdown cleaned)."""
    out: list[tuple[str, str]] = []
    for line in text.splitlines():
        found = []
        for m in URL_RE.finditer(line):
            u = m.group(0)
            # drop trailing punctuation and unbalanced ')' (markdown), keep wiki-style (x)
            while True:
                v = u.rstrip(TRAILING_PUNCT)
                if v.endswith(")") and v.count("(") < v.count(")"):
                    v = v[:-1]
                if v == u:
                    break
                u = v
            if urllib.parse.urlsplit(u).hostname:
                found.append(u)
        if not found:
            continue
        rest = line
        for u in found:
            rest = rest.replace(u, " ")
        rest = re.sub(r"\[([^\]]*)\]\(\s*\)", r"\1", rest)  # markdown [text]() leftovers
        rest = re.sub(r"[<>()\[\]]", " ", rest)
        rest = re.sub(r"^\s*(?:[-*+•>]|\d+[.)])\s*", "", rest)
        rest = re.sub(r"\s+", " ", rest)
        rest = re.sub(r"\s+([,.;:!?])", r"\1", rest).strip(" -:|,;.")
        for u in found:
            out.append((u, rest))
    return out


# ---------------------------------------------------------------- SSRF guard

def _ip_allowed(ip: ipaddress._BaseAddress) -> bool:
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return _ip_allowed(ip.ipv4_mapped)
        if ip.sixtofour is not None and not _ip_allowed(ip.sixtofour):
            return False
        if ip.teredo is not None:
            return False
    return bool(ip.is_global) and not (ip.is_multicast or ip.is_loopback or ip.is_private
                                       or ip.is_link_local or ip.is_reserved
                                       or ip.is_unspecified)


def resolve_public(host: str, port: int) -> list[tuple]:
    """Resolve host; raise BlockedURL unless every address is public. Returns addrinfo list."""
    if not host:
        raise BlockedURL("missing host")
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise BlockedURL(f"cannot resolve {host}: {e}") from e
    if not infos:
        raise BlockedURL(f"cannot resolve {host}")
    for info in infos:
        addr = str(info[4][0]).split("%", 1)[0]
        ip = ipaddress.ip_address(addr)
        if not _ip_allowed(ip):
            raise BlockedURL(f"blocked non-public address {ip} for host {host}")
    return infos


def assert_public_url(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() not in ("http", "https"):
        raise BlockedURL(f"blocked scheme {parts.scheme or '(none)'!r}; only http/https")
    if parts.username or parts.password:
        raise BlockedURL("blocked URL with embedded credentials")
    try:
        port = parts.port or (443 if parts.scheme.lower() == "https" else 80)
    except ValueError as e:
        raise BlockedURL(f"bad port: {e}") from e
    resolve_public(parts.hostname or "", port)


def _norm_host(host: str) -> str:
    h = (host or "").strip().rstrip(".")
    if not h:
        return ""
    try:
        return h.encode("idna").decode("ascii").lower().rstrip(".")
    except UnicodeError:
        return h.lower()


def _guarded_connect(host: str, port: int, timeout, *, allow_x_oembed: bool = False) -> socket.socket:
    nhost = _norm_host(host)
    if _is_x_domain(nhost) and not (allow_x_oembed and nhost == "publish.twitter.com"):
        raise BlockedURL(f"blocked X/Twitter host {nhost!r} at connect time")
    infos = resolve_public(nhost, port)
    last: Exception | None = None
    for family, socktype, proto, _canon, addr in infos:
        sock = socket.socket(family, socktype, proto)
        try:
            if timeout is not None and timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                sock.settimeout(timeout)
            sock.connect(addr)
            return sock
        except OSError as e:
            last = e
            sock.close()
    raise OSError(f"cannot connect to {host}:{port}: {last}")


class _GuardedHTTPConnection(http.client.HTTPConnection):
    allow_x_oembed = False

    def connect(self):
        self.sock = _guarded_connect(self.host, self.port, self.timeout, allow_x_oembed=self.allow_x_oembed)


class _GuardedHTTPSConnection(http.client.HTTPSConnection):
    allow_x_oembed = False

    def connect(self):
        sock = _guarded_connect(self.host, self.port, self.timeout, allow_x_oembed=self.allow_x_oembed)
        self.sock = self._context.wrap_socket(sock, server_hostname=_norm_host(self.host))


class _GuardedHTTPHandler(urllib.request.HTTPHandler):
    def __init__(self, allow_x_oembed: bool = False):
        super().__init__()
        self._allow_x_oembed = allow_x_oembed

    def http_open(self, req):
        allow = self._allow_x_oembed

        class _Conn(_GuardedHTTPConnection):
            allow_x_oembed = allow

        return self.do_open(_Conn, req)


class _GuardedHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, allow_x_oembed: bool = False):
        super().__init__(context=ssl.create_default_context())
        self._allow_x_oembed = allow_x_oembed

    def https_open(self, req):
        allow = self._allow_x_oembed

        class _Conn(_GuardedHTTPSConnection):
            allow_x_oembed = allow

        return self.do_open(_Conn, req, context=self._context)


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Disable urllib automatic redirect draining; http_get handles bounded hops manually."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_X_BLOCKED_DOMAINS = ("x.com", "twitter.com")
_OEMBED_ORIGIN = "https://publish.twitter.com"


def _origin(url: str) -> str:
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").lower()
    port = p.port
    default_port = 443 if p.scheme.lower() == "https" else 80
    netloc = host if (port is None or port == default_port) else f"{host}:{port}"
    return f"{p.scheme.lower()}://{netloc}"


def _is_x_domain(host: str) -> bool:
    h = _norm_host(host)
    return any(h == d or h.endswith("." + d) for d in _X_BLOCKED_DOMAINS)


def assert_fetch_policy(url: str, *, allow_x_oembed: bool = False,
                        pinned_origin: str | None = None) -> None:
    parts = urllib.parse.urlsplit(url)
    host = _norm_host(parts.hostname or "")
    if pinned_origin is not None and _origin(url) != pinned_origin.lower():
        raise BlockedURL(f"blocked cross-origin URL {url!r}; pinned to {pinned_origin}")
    if _is_x_domain(host):
        is_official_oembed = (allow_x_oembed and _origin(url) == _OEMBED_ORIGIN
                              and parts.path == "/oembed")
        if not is_official_oembed:
            raise BlockedURL(f"blocked X/Twitter host {host!r} (auth/policy boundary)")
    assert_public_url(url)


def _opener(allow_x_oembed: bool = False) -> urllib.request.OpenerDirector:
    # ProxyHandler({}) disables env proxies: a proxy would hide the real destination address.
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                       _GuardedHTTPHandler(allow_x_oembed=allow_x_oembed),
                                       _GuardedHTTPSHandler(allow_x_oembed=allow_x_oembed),
                                       _NoRedirectHandler)


def http_get(url: str, max_bytes: int, accept: str = "*/*", *, allow_redirects: bool = True,
             allow_x_oembed: bool = False, pinned_origin: str | None = None,
             extra_headers: dict[str, str] | None = None) -> tuple[bytes, str, bool]:
    """Guarded GET with bounded manual redirects. Returns (body, content_type, truncated)."""
    cur = url
    max_hops = 5
    for hop in range(max_hops + 1):
        assert_fetch_policy(cur, allow_x_oembed=allow_x_oembed, pinned_origin=pinned_origin)
        headers = {"User-Agent": USER_AGENT, "Accept": accept}
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(cur, headers=headers)
        try:
            with _opener(allow_x_oembed=allow_x_oembed).open(req, timeout=TIMEOUT) as resp:
                body = resp.read(max_bytes + 1)
                ctype = resp.headers.get("Content-Type", "") or ""
            truncated = len(body) > max_bytes
            return body[:max_bytes], ctype, truncated
        except urllib.error.HTTPError as e:
            code = e.code
            loc = e.headers.get("Location") if e.headers else None
            # Close redirect response immediately without draining an unbounded body.
            e.close()
            if code in (301, 302, 303, 307, 308) and loc:
                if not allow_redirects:
                    raise BlockedURL(f"redirect refused ({code}) for pinned/no-redirect request") from e
                if hop >= max_hops:
                    raise BlockedURL(f"too many redirects (>{max_hops})") from e
                nxt = urllib.parse.urljoin(cur, loc)
                if extra_headers and _origin(nxt) != _origin(cur):
                    extra_headers = None
                cur = nxt
                continue
            raise
    raise BlockedURL("too many redirects")


# ---------------------------------------------------------------- feeds

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def parse_feed(data: bytes) -> dict:
    """Parse RSS 2.0, RSS 1.0 (RDF), or Atom. Returns {title, entries:[{title, link, published}]}."""
    if re.search(rb"<!(DOCTYPE|ENTITY)", data, re.I):
        raise ValueError("feed declares a DOCTYPE/ENTITY; refused (entity expansion risk)")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        raise ValueError(f"feed XML parse error: {e}") from e
    if _local(root.tag) not in ("rss", "feed", "rdf"):
        raise ValueError(f"not an RSS/Atom feed (root <{_local(root.tag)}>)")
    feed_title = ""
    for el in root.iter():
        if _local(el.tag) in ("channel", "feed"):
            for child in el:
                if _local(child.tag) == "title":
                    feed_title = (child.text or "").strip()
                    break
            break
    if not feed_title and _local(root.tag) == "feed":
        for child in root:
            if _local(child.tag) == "title":
                feed_title = (child.text or "").strip()
    entries = []
    for el in root.iter():
        if _local(el.tag) not in ("item", "entry"):
            continue
        title = link = published = guid = ""
        for child in el:
            name = _local(child.tag)
            text = (child.text or "").strip()
            if name == "title":
                title = text
            elif name == "link":
                href = child.get("href")
                if href is not None:
                    if child.get("rel", "alternate") == "alternate" and not link:
                        link = href.strip()
                elif text and not link:
                    link = text
            elif name == "guid" and child.get("isPermaLink", "true") != "false":
                guid = text
            elif name in ("pubdate", "published", "updated", "date") and not published:
                published = text
        link = link or (guid if guid.startswith(("http://", "https://")) else "")
        if link:
            entries.append({"title": title, "link": link, "published": published})
    return {"title": feed_title, "entries": entries}


# ---------------------------------------------------------------- HTML

class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template", "iframe", "head"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._skip = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        elif tag in self.SKIP:
            self._skip += 1
        elif tag in ("p", "br", "div", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.parts.append(data)


def html_to_text(markup: str) -> tuple[str, str]:
    p = _TextExtractor()
    p.feed(markup)
    p.close()
    text = "".join(p.parts)
    text = "\n".join(re.sub(r"[ \t\r\f\v]+", " ", ln).strip() for ln in text.splitlines())
    text = re.sub(r"\n{2,}", "\n", text).strip()
    return re.sub(r"\s+", " ", html.unescape(p.title)).strip(), text


def _decode(body: bytes, ctype: str) -> str:
    m = re.search(r"charset=([\w.-]+)", ctype or "", re.I)
    enc = m.group(1) if m else "utf-8"
    try:
        return body.decode(enc, errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


# ---------------------------------------------------------------- queue

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def item_id(canonical: str) -> str:
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def load_queue(path: str) -> list[dict]:
    items = []
    if not os.path.exists(path):
        return items
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SystemExit(f"seed-intake: {path}:{n}: invalid JSON line: {e}")
    return items


def save_queue(path: str, items: list[dict]) -> None:
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".seed-queue.", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            for it in items:
                f.write(json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def make_record(url: str, note: str = "", tags: list[str] | None = None, source: str = "") -> dict:
    canonical = canonicalize_url(url)
    rec = {
        "id": item_id(canonical),
        "url": url,
        "canonical_url": canonical,
        "kind": classify(canonical),
        "status": "pending",
        "added_at": now_iso(),
        "note": note,
        "tags": list(tags or []),
    }
    if source:
        rec["source"] = source
    return rec


def add_records(path: str, candidates: list[tuple[str, str]], tags: list[str],
                source: str = "") -> tuple[list[dict], int]:
    items = load_queue(path)
    seen = {it.get("canonical_url") for it in items}
    new, dupes = [], 0
    for url, note in candidates:
        parts = urllib.parse.urlsplit(url.strip())
        if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
            print(f"seed-intake: skipped non-http(s) input: {url!r}", file=sys.stderr)
            continue
        rec = make_record(url.strip(), note, tags, source)
        if rec["canonical_url"] in seen:
            dupes += 1
            continue
        seen.add(rec["canonical_url"])
        new.append(rec)
    if new:
        d = os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            for rec in new:
                f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return new, dupes


# ---------------------------------------------------------------- fetchers

_GITHUB_API_ORIGIN = "https://api.github.com"


def github_api(path: str, raw: bool = False):
    """GET api.github.com/<path> through the bounded, guarded HTTPS transport (pinned origin, no redirects)."""
    path = path.lstrip("/")
    accept = "application/vnd.github.raw" if raw else "application/vnd.github+json"
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    extra = {"Authorization": f"Bearer {token}", "X-GitHub-Api-Version": "2022-11-28"} if token else {
        "X-GitHub-Api-Version": "2022-11-28"
    }
    body, _ctype, truncated = http_get(
        f"{_GITHUB_API_ORIGIN}/{path}", API_MAX_BYTES, accept,
        allow_redirects=False, pinned_origin=_GITHUB_API_ORIGIN, extra_headers=extra,
    )
    if truncated and not raw:
        raise ValueError(f"GitHub JSON response exceeded {API_MAX_BYTES} bytes; refused")
    out = body.decode("utf-8", errors="replace")
    return out if raw else json.loads(out)


def fetch_github(item: dict) -> dict:
    parts = urllib.parse.urlsplit(item["canonical_url"])
    segs = [urllib.parse.quote(s, safe="") for s in parts.path.split("/") if s]
    kind = item["kind"]
    if kind == "github_gist":
        gid = segs[-1]
        g = github_api(f"gists/{gid}")
        files = list((g.get("files") or {}).keys())
        first = next(iter((g.get("files") or {}).values()), {}) or {}
        return {"title": g.get("description") or f"gist {gid}",
                "excerpt": (first.get("content") or "")[:EXCERPT_CHARS],
                "meta": {"owner": (g.get("owner") or {}).get("login"),
                         "files": files[:MAX_FILES], "updated_at": g.get("updated_at")}}
    owner, repo = segs[0], segs[1]
    if kind == "github_issue":
        num = segs[3]
        it = github_api(f"repos/{owner}/{repo}/issues/{num}")
        return {"title": it.get("title") or "",
                "excerpt": (it.get("body") or "")[:EXCERPT_CHARS],
                "meta": {"state": it.get("state"), "number": it.get("number"),
                         "is_pull": "pull_request" in it,
                         "labels": [lb.get("name") for lb in it.get("labels") or []
                                    if isinstance(lb, dict)],
                         "comments": it.get("comments"), "updated_at": it.get("updated_at")}}
    r = github_api(f"repos/{owner}/{repo}")
    readme = ""
    try:
        readme = github_api(f"repos/{owner}/{repo}/readme", raw=True)[:README_CHARS]
    except Exception as e:  # README missing is normal; record why
        readme = ""
        r.setdefault("_readme_error", str(e)[:200])
    files: list[str] = []
    try:
        listing = github_api(f"repos/{owner}/{repo}/contents")
        files = [f"{x.get('name')}{'/' if x.get('type') == 'dir' else ''}"
                 for x in listing if isinstance(x, dict)][:MAX_FILES]
    except Exception as e:
        r.setdefault("_files_error", str(e)[:200])
    meta = {"full_name": r.get("full_name"), "description": r.get("description"),
            "stars": r.get("stargazers_count"), "language": r.get("language"),
            "license": (r.get("license") or {}).get("spdx_id"), "topics": r.get("topics") or [],
            "pushed_at": r.get("pushed_at"), "archived": r.get("archived"), "files": files}
    for k in ("_readme_error", "_files_error"):
        if k in r:
            meta[k.lstrip("_")] = r[k]
    return {"title": r.get("full_name") or f"{owner}/{repo}", "excerpt": readme, "meta": meta}


def fetch_web(item: dict) -> dict:
    body, ctype, truncated = http_get(item["url"], WEB_MAX_BYTES,
                                      "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5")
    meta = {"content_type": ctype.split(";")[0].strip(), "bytes": len(body),
            "truncated": truncated}
    ctl = ctype.lower()
    if "html" in ctl or (not ctl and body.lstrip()[:15].lower().startswith((b"<!doctype", b"<html"))):
        title, text = html_to_text(_decode(body, ctype))
        return {"title": title, "excerpt": text[:EXCERPT_CHARS], "meta": meta}
    if ctl.startswith("text/") or "json" in ctl or "xml" in ctl:
        return {"title": "", "excerpt": _decode(body, ctype)[:EXCERPT_CHARS], "meta": meta}
    meta["note"] = "non-text content; no excerpt"
    return {"title": "", "excerpt": "", "meta": meta}


def fetch_feed_item(item: dict) -> dict:
    body, _ctype, truncated = http_get(item["url"], FEED_MAX_BYTES,
                                       "application/rss+xml,application/atom+xml,application/xml,text/xml")
    if truncated:
        raise ValueError(f"feed larger than {FEED_MAX_BYTES} bytes; refused")
    feed = parse_feed(body)
    lines = [f"- {e['title'] or e['link']} <{e['link']}>" for e in feed["entries"][:10]]
    return {"title": feed["title"], "excerpt": "\n".join(lines),
            "meta": {"entries": len(feed["entries"])}}


def fetch_x_oembed(item: dict) -> dict:
    q = urllib.parse.urlencode({"url": item["canonical_url"], "omit_script": "true",
                                "dnt": "true"})
    body, _ctype, _t = http_get(
        f"{_OEMBED_ORIGIN}/oembed?{q}", API_MAX_BYTES, "application/json",
        allow_redirects=False, allow_x_oembed=True, pinned_origin=_OEMBED_ORIGIN,
    )
    data = json.loads(body.decode("utf-8", errors="replace"))
    _title, text = html_to_text(data.get("html") or "")
    return {"title": f"{data.get('author_name') or ''} on X".strip(),
            "excerpt": text[:EXCERPT_CHARS],
            "meta": {"author_name": data.get("author_name"), "author_url": data.get("author_url"),
                     "source": "publish.twitter.com/oembed"}}


def _is_x_host(item: dict) -> bool:
    return (urllib.parse.urlsplit(item.get("canonical_url", "")).hostname or "") == "x.com"


def fetch_one(item: dict, allow_x_oembed: bool = False) -> dict:
    """Resolve one item in place; never raises. Returns the item."""
    item.pop("error", None)
    item["fetched_at"] = now_iso()
    kind = item.get("kind")
    try:
        if kind == "x_status" or _is_x_host(item):
            if not (allow_x_oembed and kind == "x_status"):
                item["status"] = "unresolved_auth_boundary"
                item["reason"] = ("X content needs login or a third-party proxy; "
                                  "rerun with --allow-x-oembed for the official oEmbed endpoint")
                return item
            result = fetch_x_oembed(item)
        elif kind in ("github_repo", "github_gist", "github_issue"):
            result = fetch_github(item)
        elif kind == "rss_feed":
            result = fetch_feed_item(item)
        else:
            result = fetch_web(item)
        item.update(result)
        item.pop("reason", None)
        item["status"] = "fetched"
    except Exception as e:  # per-item isolation: record, keep the batch going
        item["status"] = "error"
        item["error"] = f"{type(e).__name__}: {e}"[:500]
    return item


# ---------------------------------------------------------------- commands

def _read_source(src: str) -> str:
    if src == "-":
        return sys.stdin.read()
    with open(src, encoding="utf-8", errors="replace") as f:
        return f.read()


def cmd_add(a) -> int:
    candidates: list[tuple[str, str]] = []
    for arg in a.inputs:
        if arg == "-" or os.path.isfile(arg):
            candidates += extract_urls(_read_source(arg))
        else:
            candidates.append((arg, ""))
    for src in a.from_text or []:
        candidates += extract_urls(_read_source(src))
    if a.note:
        candidates = [(u, a.note if not n else f"{a.note} | {n}") for u, n in candidates]
    if not candidates:
        print("seed-intake: no URLs found in input", file=sys.stderr)
        return 1
    new, dupes = add_records(a.queue, candidates, a.tag or [])
    for rec in new:
        print(f"+ {rec['id']} {rec['kind']:<12} {rec['canonical_url']}")
    print(f"added {len(new)}, skipped {dupes} duplicate(s)")
    return 0


def cmd_ingest_feed(a) -> int:
    try:
        body, _ctype, truncated = http_get(a.feed_url, FEED_MAX_BYTES,
                                           "application/rss+xml,application/atom+xml,application/xml,text/xml")
        if truncated:
            raise ValueError(f"feed larger than {FEED_MAX_BYTES} bytes; refused")
        feed = parse_feed(body)
    except Exception as e:
        print(f"seed-intake: feed error: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    entries = feed["entries"][: a.limit] if a.limit else feed["entries"]
    cands = [(e["link"], e["title"]) for e in entries]
    new, dupes = add_records(a.queue, cands, a.tag or [], source=canonicalize_url(a.feed_url))
    for rec in new:
        print(f"+ {rec['id']} {rec['kind']:<12} {rec['canonical_url']}")
    print(f"feed {feed['title']!r}: {len(entries)} entries, added {len(new)}, "
          f"skipped {dupes} duplicate(s)")
    return 0


def cmd_fetch(a) -> int:
    items = load_queue(a.queue)
    wanted = {"pending"} | ({"error"} if a.retry_errors else set())
    picked = []
    for it in items:
        st = it.get("status")
        if st in wanted or (a.allow_x_oembed and st == "unresolved_auth_boundary"
                            and it.get("kind") == "x_status"):
            picked.append(it)
    if a.limit:
        picked = picked[: a.limit]
    counts: dict[str, int] = {}
    for it in picked:
        fetch_one(it, allow_x_oembed=a.allow_x_oembed)
        counts[it["status"]] = counts.get(it["status"], 0) + 1
        line = f"{it['status']:<24} {it['id']} {it['canonical_url']}"
        if it["status"] == "error":
            line += f"  ({it['error']})"
        print(line)
        save_queue(a.queue, items)  # checkpoint after every item
    summary = ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "nothing pending"
    print(f"fetch: {len(picked)} item(s): {summary}")
    return 0


def cmd_list(a) -> int:
    items = load_queue(a.queue)
    if a.status:
        items = [it for it in items if it.get("status") in a.status]
    if a.json:
        print(json.dumps(items, ensure_ascii=False, indent=2))
        return 0
    counts: dict[str, int] = {}
    for it in items:
        counts[it.get("status", "?")] = counts.get(it.get("status", "?"), 0) + 1
        url = it.get("canonical_url", "")
        url = url if len(url) <= 70 else url[:67] + "..."
        print(f"{it.get('id', ''):<12}  {it.get('status', ''):<24}  {it.get('kind', ''):<12}  {url}")
    print(f"{len(items)} item(s)" + (": " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
                                     if counts else ""))
    return 0


def render_digest(items: list[dict]) -> str:
    out = [f"# Seed digest ({len(items)} item(s), {now_iso()})", ""]
    for it in items:
        title = (it.get("title") or it.get("note") or it.get("canonical_url") or "").strip()
        title = title.replace("\n", " ")[:160]
        out.append(f"## [{title}]({it.get('url')})")
        out.append(f"- kind: {it.get('kind')} · status: {it.get('status')} · id: {it.get('id')}")
        if it.get("note") and it.get("note") != title:
            out.append(f"- note: {it['note']}")
        if it.get("tags"):
            out.append(f"- tags: {', '.join(it['tags'])}")
        meta = it.get("meta") or {}
        if it.get("kind") == "github_repo" and meta:
            bits = [f"{k}: {meta[k]}" for k in ("description", "stars", "language", "license",
                                                 "pushed_at") if meta.get(k) not in (None, "")]
            if bits:
                out.append("- " + " · ".join(str(b) for b in bits))
            if meta.get("files"):
                out.append(f"- files: {', '.join(meta['files'][:30])}")
        if it.get("error"):
            out.append(f"- error: {it['error']}")
        if it.get("reason"):
            out.append(f"- reason: {it['reason']}")
        excerpt = (it.get("excerpt") or "").strip()
        if excerpt:
            ex = re.sub(r"\n{2,}", "\n", excerpt)[:600]
            out.append("")
            out += ["> " + ln for ln in ex.splitlines() if ln.strip()]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def cmd_digest(a) -> int:
    items = load_queue(a.queue)
    if a.status != "all":
        items = [it for it in items if it.get("status") == a.status]
    text = render_digest(items)
    if a.out:
        d = os.path.dirname(os.path.abspath(a.out))
        os.makedirs(d, exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {a.out} ({len(items)} item(s))")
    else:
        sys.stdout.write(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="seed_intake.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("add", help="add URLs / files / stdin dumps to the queue")
    s.add_argument("--queue", required=True, help="queue JSONL path")
    s.add_argument("inputs", nargs="*", help="URL, text file of pasted URLs, or - for stdin")
    s.add_argument("--from-text", action="append", metavar="FILE",
                   help="extract every URL (with its line as note) from FILE or - (repeatable)")
    s.add_argument("--note", default="", help="note attached to every added item")
    s.add_argument("--tag", action="append", help="tag (repeatable)")
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("ingest-feed", help="add entries from a public RSS/Atom feed")
    s.add_argument("--queue", required=True)
    s.add_argument("feed_url")
    s.add_argument("--limit", type=int, default=50, help="max entries (0 = all; default 50)")
    s.add_argument("--tag", action="append")
    s.set_defaults(func=cmd_ingest_feed)

    s = sub.add_parser("fetch", help="resolve pending items (cookie-free)")
    s.add_argument("--queue", required=True)
    s.add_argument("--limit", type=int, default=20, help="max items this run (0 = all; default 20)")
    s.add_argument("--allow-x-oembed", action="store_true",
                   help="resolve X statuses via official publish.twitter.com oEmbed")
    s.add_argument("--retry-errors", action="store_true", help="also retry items in error")
    s.set_defaults(func=cmd_fetch)

    s = sub.add_parser("list", help="show queue")
    s.add_argument("--queue", required=True)
    s.add_argument("--status", action="append", choices=STATUSES)
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("digest", help="markdown digest")
    s.add_argument("--queue", required=True)
    s.add_argument("--out", help="write here instead of stdout")
    s.add_argument("--status", default="fetched", choices=("all",) + STATUSES)
    s.set_defaults(func=cmd_digest)
    return p


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    if a.cmd == "add" and not a.inputs and not a.from_text:
        build_parser().error("add: give URLs, files, -, or --from-text")
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
