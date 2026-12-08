"""Offline tests for seed_intake.py: every network path is mocked."""
import contextlib
import io
import json
import os
import re
import socket
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import seed_intake as si  # noqa: E402

REPO = os.path.realpath(os.path.join(HERE, "..", ".."))


def fake_addrinfo(ip):
    fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
    addr = (ip, 443, 0, 0) if fam == socket.AF_INET6 else (ip, 443)
    return lambda *a, **k: [(fam, socket.SOCK_STREAM, 6, "", addr)]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def no_network(*a, **k):
    raise AssertionError("unexpected network call")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.q = os.path.join(self.tmp.name, "queue.jsonl")
        guard = mock.patch.object(socket, "getaddrinfo", side_effect=no_network)
        guard.start()
        self.addCleanup(guard.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = si.main(list(argv))
        return rc, out.getvalue(), err.getvalue()


class Canonicalize(unittest.TestCase):
    def test_strips_tracking_and_trailing_slash(self):
        self.assertEqual(
            si.canonicalize_url("https://Example.com/a/b/?utm_source=x&utm_medium=y&id=3&s=20&t=abc#frag"),
            "https://example.com/a/b?id=3")

    def test_twitter_to_x_and_status_normalized(self):
        for u in ("https://twitter.com/jack/status/20?s=20&t=xyz",
                  "https://mobile.twitter.com/jack/status/20/",
                  "https://www.x.com/jack/status/20/photo/1"):
            self.assertEqual(si.canonicalize_url(u), "https://x.com/jack/status/20")

    def test_www_and_default_port_and_git_suffix(self):
        self.assertEqual(si.canonicalize_url("https://www.github.com:443/o/r.git/"),
                         "https://github.com/o/r")

    def test_query_sorted_stable(self):
        self.assertEqual(si.canonicalize_url("https://a.io/p?b=2&a=1"),
                         si.canonicalize_url("https://a.io/p?a=1&b=2"))


class Classify(unittest.TestCase):
    def test_kinds(self):
        cases = {
            "https://github.com/o/r": "github_repo",
            "https://github.com/o/r/tree/main/src": "github_repo",
            "https://github.com/o/r/issues/12": "github_issue",
            "https://github.com/o/r/pull/7": "github_issue",
            "https://gist.github.com/u/abc123": "github_gist",
            "https://twitter.com/u/status/1": "x_status",
            "https://blog.example.com/feed.xml": "rss_feed",
            "https://example.com/rss": "rss_feed",
            "https://example.com/atom.xml": "rss_feed",
            "https://example.com/post/hello": "web_url",
            "https://github.com/o": "web_url",
        }
        for url, kind in cases.items():
            self.assertEqual(si.classify(si.canonicalize_url(url)), kind, url)


class Extract(unittest.TestCase):
    def test_bulk_text_with_notes(self):
        text = ("Some pasted dump:\n"
                "- great agent repo https://github.com/o/r, worth a look\n"
                "* [blog post](https://example.com/post?utm_source=tw).\n"
                "1. https://twitter.com/u/status/5 thread on evals\n"
                "no url here\n"
                "two: https://a.io/x and https://b.io/y\n"
                "wiki https://en.wikipedia.org/wiki/Foo_(bar) end\n")
        pairs = si.extract_urls(text)
        urls = [u for u, _ in pairs]
        self.assertEqual(urls, ["https://github.com/o/r", "https://example.com/post?utm_source=tw",
                                "https://twitter.com/u/status/5", "https://a.io/x", "https://b.io/y",
                                "https://en.wikipedia.org/wiki/Foo_(bar)"])
        notes = dict(pairs)
        self.assertEqual(notes["https://github.com/o/r"], "great agent repo, worth a look")
        self.assertEqual(notes["https://example.com/post?utm_source=tw"], "blog post")
        self.assertEqual(notes["https://twitter.com/u/status/5"], "thread on evals")


class AddDedupe(Base):
    def test_add_dedupes_by_canonical(self):
        rc, out, _ = self.run_cli("add", "--queue", self.q, "https://github.com/o/r/",
                                  "https://www.github.com/o/r?utm_source=x", "--tag", "agents",
                                  "--note", "hi")
        self.assertEqual(rc, 0)
        self.assertIn("added 1, skipped 1", out)
        rc, out, _ = self.run_cli("add", "--queue", self.q, "https://github.com/o/r")
        self.assertIn("added 0, skipped 1", out)
        items = si.load_queue(self.q)
        self.assertEqual(len(items), 1)
        rec = items[0]
        for key in ("id", "url", "canonical_url", "kind", "status", "added_at", "note", "tags"):
            self.assertIn(key, rec)
        self.assertEqual((rec["kind"], rec["status"], rec["tags"], rec["note"]),
                         ("github_repo", "pending", ["agents"], "hi"))
        self.assertEqual(rec["id"], si.item_id("https://github.com/o/r"))

    def test_add_from_text_file_and_stdin(self):
        dump = os.path.join(self.tmp.name, "dump.txt")
        with open(dump, "w") as f:
            f.write("look https://a.io/x\nand https://b.io/y?utm_campaign=z\nhttps://a.io/x/\n")
        rc, out, _ = self.run_cli("add", "--queue", self.q, "--from-text", dump)
        self.assertIn("added 2, skipped 1", out)
        with mock.patch.object(sys, "stdin", io.StringIO("new https://c.io/z\n")):
            rc, out, _ = self.run_cli("add", "--queue", self.q, "-")
        self.assertIn("added 1", out)
        notes = {i["canonical_url"]: i["note"] for i in si.load_queue(self.q)}
        self.assertEqual(notes["https://c.io/z"], "new")
        self.assertEqual(notes["https://a.io/x"], "look")

    def test_non_http_rejected(self):
        rc, out, err = self.run_cli("add", "--queue", self.q, "file:///etc/passwd")
        self.assertEqual(si.load_queue(self.q), [])


class SSRF(unittest.TestCase):
    def assertBlocked(self, ip, url="https://evil.example/"):
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo(ip)):
            with self.assertRaises(si.BlockedURL):
                si.assert_public_url(url)

    def test_blocks_private_and_loopback(self):
        for ip in ("127.0.0.1", "127.8.9.10", "169.254.169.254", "10.0.0.1", "192.168.1.1",
                   "172.16.0.5", "100.64.0.1", "0.0.0.0", "::1", "fe80::1", "fd00::1",
                   "::ffff:127.0.0.1", "::ffff:169.254.169.254", "224.0.0.1"):
            self.assertBlocked(ip)

    def test_allows_public(self):
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo("93.184.216.34")):
            si.assert_public_url("https://example.com/x")

    def test_mixed_resolution_blocked(self):
        infos = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
                 (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]
        with mock.patch.object(socket, "getaddrinfo", return_value=infos):
            with self.assertRaises(si.BlockedURL):
                si.assert_public_url("https://rebind.example/")

    def test_blocks_schemes_and_credentials(self):
        for url in ("file:///etc/passwd", "ftp://example.com/x", "gopher://x/", "javascript:alert(1)",
                    "https://user:pw@example.com/"):
            with self.assertRaises(si.BlockedURL):
                si.assert_public_url(url)

    def test_connect_time_guard_blocks_loopback(self):
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo("127.0.0.1")), \
                mock.patch.object(socket, "socket", side_effect=AssertionError("socket opened")):
            with self.assertRaises(si.BlockedURL):
                si._guarded_connect("localhost", 80, 5)

    def test_redirect_to_private_and_x_blocked_without_draining_body(self):
        drained = {"called": False}

        class Fake302(si.urllib.error.HTTPError):
            def __init__(self, loc):
                super().__init__("https://a.example/", 302, "Found", {"Location": loc}, None)
            def read(self, *a, **k):
                drained["called"] = True
                return b"huge"
            def close(self):
                pass

        fake_opener = mock.Mock()
        fake_opener.open.side_effect = Fake302("http://metadata.internal/latest")
        with mock.patch.object(socket, "getaddrinfo", side_effect=lambda h, *a, **k:
                               fake_addrinfo("93.184.216.34")() if h == "a.example" else fake_addrinfo("169.254.169.254")()), \
                mock.patch.object(si, "_opener", return_value=fake_opener):
            with self.assertRaises(si.BlockedURL):
                si.http_get("https://a.example/", 100)
        self.assertFalse(drained["called"])

        # Redirect to X/Twitter is blocked by default policy even on public IP!
        fake_opener.open.side_effect = Fake302("https://x.com/u/status/1")
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo("93.184.216.34")), \
                mock.patch.object(si, "_opener", return_value=fake_opener):
            with self.assertRaises(si.BlockedURL):
                si.http_get("https://a.example/", 100)

        # Pinned oEmbed refuses any redirect off publish.twitter.com
        fake_opener.open.side_effect = Fake302("https://evil.example/oembed")
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo("93.184.216.34")), \
                mock.patch.object(si, "_opener", return_value=fake_opener):
            with self.assertRaises(si.BlockedURL):
                si.http_get("https://publish.twitter.com/oembed?url=x", 100,
                            allow_redirects=False, allow_x_oembed=True,
                            pinned_origin="https://publish.twitter.com")

    def test_http_get_blocks_before_opening(self):
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo("10.0.0.1")), \
                mock.patch.object(si, "_opener", side_effect=AssertionError("opened")):
            with self.assertRaises(si.BlockedURL):
                si.http_get("https://internal.example/", 100)

    def test_opener_has_no_cookies_or_proxies(self):
        op = si._opener()
        names = [type(h).__name__ for h in op.handlers]
        self.assertNotIn("HTTPCookieProcessor", names)
        with mock.patch.dict(os.environ, {"https_proxy": "http://proxy.invalid:1", "http_proxy": "http://proxy.invalid:1"}):
            op = si._opener()
        self.assertFalse(any(isinstance(h, si.urllib.request.ProxyHandler) and h.proxies for h in op.handlers))
        self.assertIn("_GuardedHTTPSHandler", names)
        self.assertIn("_NoRedirectHandler", names)
        self.assertNotIn("HTTPSHandler", names)


RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>Blog</title>
<item><title>One</title><link>https://blog.example.com/one?utm_source=rss</link><pubDate>Mon</pubDate></item>
<item><title>Two</title><guid isPermaLink="true">https://blog.example.com/two</guid></item>
<item><title>No link</title></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Atom Feed</title>
<entry><title>A1</title><link rel="alternate" href="https://atom.example/a1"/>
<link rel="edit" href="https://atom.example/edit/a1"/><updated>2026-01-01</updated></entry>
<entry><title>A2</title><link href="https://atom.example/a2/"/></entry>
</feed>"""


class Feeds(Base):
    def test_parse_rss(self):
        f = si.parse_feed(RSS)
        self.assertEqual(f["title"], "Blog")
        self.assertEqual([e["link"] for e in f["entries"]],
                         ["https://blog.example.com/one?utm_source=rss", "https://blog.example.com/two"])

    def test_parse_atom(self):
        f = si.parse_feed(ATOM)
        self.assertEqual(f["title"], "Atom Feed")
        self.assertEqual([(e["title"], e["link"]) for e in f["entries"]],
                         [("A1", "https://atom.example/a1"), ("A2", "https://atom.example/a2/")])

    def test_rejects_doctype_and_non_feed(self):
        with self.assertRaises(ValueError):
            si.parse_feed(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaa">]><rss/>')
        with self.assertRaises(ValueError):
            si.parse_feed(b"<html><body/></html>")

    def test_ingest_feed_dedupes_and_limits(self):
        with mock.patch.object(si, "http_get", return_value=(RSS, "application/rss+xml", False)):
            rc, out, _ = self.run_cli("ingest-feed", "--queue", self.q, "https://blog.example.com/feed",
                                      "--tag", "blog")
            self.assertEqual(rc, 0)
            self.assertIn("added 2", out)
            rc, out, _ = self.run_cli("ingest-feed", "--queue", self.q, "https://blog.example.com/feed")
            self.assertIn("added 0, skipped 2", out)
        items = si.load_queue(self.q)
        self.assertEqual(items[0]["canonical_url"], "https://blog.example.com/one")
        self.assertEqual(items[0]["note"], "One")
        self.assertEqual(items[0]["tags"], ["blog"])
        self.assertEqual(items[0]["source"], "https://blog.example.com/feed")

    def test_ingest_feed_limit(self):
        with mock.patch.object(si, "http_get", return_value=(ATOM, "application/atom+xml", False)):
            self.run_cli("ingest-feed", "--queue", self.q, "https://atom.example/feed", "--limit", "1")
        self.assertEqual(len(si.load_queue(self.q)), 1)

    def test_ingest_feed_blocked_ip_reports_error(self):
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo("127.0.0.1")):
            rc, out, err = self.run_cli("ingest-feed", "--queue", self.q, "http://localhost:8080/feed")
        self.assertEqual(rc, 1)
        self.assertIn("BlockedURL", err)
        self.assertFalse(os.path.exists(self.q))

    def test_oversized_feed_refused(self):
        with mock.patch.object(si, "http_get", return_value=(RSS, "", True)):
            rc, _, err = self.run_cli("ingest-feed", "--queue", self.q, "https://x.example/feed")
        self.assertEqual(rc, 1)
        self.assertIn("larger than", err)


class Fetch(Base):
    def add(self, *urls):
        si.add_records(self.q, [(u, "") for u in urls], [])

    def test_x_status_default_unresolved_no_network(self):
        self.add("https://twitter.com/u/status/9")
        with mock.patch.object(si, "http_get", side_effect=AssertionError("network")) as hg:
            rc, out, _ = self.run_cli("fetch", "--queue", self.q)
        hg.assert_not_called()
        it = si.load_queue(self.q)[0]
        self.assertEqual(it["status"], "unresolved_auth_boundary")
        self.assertNotIn("fxtwitter", json.dumps(it).lower())
        self.assertNotIn("fxtwitter", read(os.path.join(HERE, "seed_intake.py")).lower())

    def test_x_oembed_opt_in_uses_official_endpoint(self):
        self.add("https://twitter.com/u/status/9")
        self.run_cli("fetch", "--queue", self.q)  # marks unresolved first
        payload = json.dumps({"author_name": "U", "author_url": "https://twitter.com/u",
                              "html": "<blockquote><p>hello world</p></blockquote>"}).encode()
        with mock.patch.object(si, "http_get", return_value=(payload, "application/json", False)) as hg:
            self.run_cli("fetch", "--queue", self.q, "--allow-x-oembed")
        called = hg.call_args[0][0]
        self.assertTrue(called.startswith("https://publish.twitter.com/oembed?"), called)
        self.assertIn("x.com%2Fu%2Fstatus%2F9", called)
        it = si.load_queue(self.q)[0]
        self.assertEqual(it["status"], "fetched")
        self.assertIn("hello world", it["excerpt"])

    def test_web_fetch_extracts_title_and_text(self):
        self.add("https://example.com/post")
        page = (b"<html><head><title>Hello &amp; Bye</title><style>x{}</style></head>"
                b"<body><script>evil()</script><h1>Head</h1><p>Body text.</p></body></html>")
        with mock.patch.object(si, "http_get", return_value=(page, "text/html; charset=utf-8", False)):
            self.run_cli("fetch", "--queue", self.q)
        it = si.load_queue(self.q)[0]
        self.assertEqual(it["status"], "fetched")
        self.assertEqual(it["title"], "Hello & Bye")
        self.assertIn("Body text.", it["excerpt"])
        self.assertNotIn("evil", it["excerpt"])

    def test_one_error_does_not_stop_batch(self):
        self.add("https://bad.example/x", "https://good.example/y")

        def fake(url, *a, **k):
            if "bad" in url:
                raise OSError("boom")
            return b"<title>ok</title>", "text/html", False
        with mock.patch.object(si, "http_get", side_effect=fake):
            rc, out, _ = self.run_cli("fetch", "--queue", self.q)
        self.assertEqual(rc, 0)
        st = {i["canonical_url"]: i for i in si.load_queue(self.q)}
        self.assertEqual(st["https://bad.example/x"]["status"], "error")
        self.assertIn("boom", st["https://bad.example/x"]["error"])
        self.assertEqual(st["https://good.example/y"]["status"], "fetched")

    def test_real_ssrf_in_fetch_marks_error(self):
        self.add("http://169.254.169.254/latest/meta-data")
        with mock.patch.object(socket, "getaddrinfo", side_effect=fake_addrinfo("169.254.169.254")):
            self.run_cli("fetch", "--queue", self.q)
        it = si.load_queue(self.q)[0]
        self.assertEqual(it["status"], "error")
        self.assertIn("BlockedURL", it["error"])

    def test_github_repo_via_guarded_rest(self):
        self.add("https://github.com/o/r")
        calls = []

        def fake_http(url, max_bytes, accept="*/*", **kw):
            calls.append((url, accept, kw))
            self.assertIs(kw.get("allow_redirects"), False)
            self.assertEqual(kw.get("pinned_origin"), "https://api.github.com")
            if url.endswith("/repos/o/r"):
                return (json.dumps({"full_name": "o/r", "description": "d", "stargazers_count": 5,
                                    "language": "Python", "license": {"spdx_id": "MIT"}}).encode(),
                        "application/json", False)
            if url.endswith("/repos/o/r/readme"):
                return (b"# R\nreadme body", "application/vnd.github.raw", False)
            if url.endswith("/repos/o/r/contents"):
                return (json.dumps([{"name": "src", "type": "dir"}, {"name": "README.md", "type": "file"}]).encode(),
                        "application/json", False)
            raise AssertionError(url)
        with mock.patch.object(si, "http_get", side_effect=fake_http):
            self.run_cli("fetch", "--queue", self.q)
        it = si.load_queue(self.q)[0]
        self.assertEqual(it["status"], "fetched")
        self.assertEqual(it["meta"]["stars"], 5)
        self.assertEqual(it["meta"]["files"], ["src/", "README.md"])
        self.assertIn("readme body", it["excerpt"])
        self.assertEqual(calls[1][1], "application/vnd.github.raw")

    def test_github_issue_via_public_rest(self):
        self.add("https://github.com/o/r/issues/3")
        body = json.dumps({"title": "Bug", "body": "details", "state": "open", "number": 3,
                           "labels": [{"name": "bug"}]}).encode()
        with mock.patch.object(si.shutil, "which", return_value=None), \
                mock.patch.object(si, "http_get", return_value=(body, "application/json", False)) as hg:
            self.run_cli("fetch", "--queue", self.q)
        self.assertEqual(hg.call_args[0][0], "https://api.github.com/repos/o/r/issues/3")
        it = si.load_queue(self.q)[0]
        self.assertEqual((it["title"], it["meta"]["labels"]), ("Bug", ["bug"]))

    def test_gist(self):
        self.add("https://gist.github.com/u/abc")
        body = json.dumps({"description": "g", "files": {"a.py": {"content": "print(1)"}},
                           "owner": {"login": "u"}}).encode()
        with mock.patch.object(si.shutil, "which", return_value=None), \
                mock.patch.object(si, "http_get", return_value=(body, "application/json", False)):
            self.run_cli("fetch", "--queue", self.q)
        it = si.load_queue(self.q)[0]
        self.assertEqual((it["status"], it["excerpt"], it["meta"]["files"]), ("fetched", "print(1)", ["a.py"]))

    def test_limit_and_retry_errors(self):
        self.add("https://a.example/1", "https://a.example/2")
        with mock.patch.object(si, "http_get", side_effect=OSError("down")):
            self.run_cli("fetch", "--queue", self.q, "--limit", "1")
        st = [i["status"] for i in si.load_queue(self.q)]
        self.assertEqual(st, ["error", "pending"])
        with mock.patch.object(si, "http_get", return_value=(b"ok", "text/plain", False)):
            self.run_cli("fetch", "--queue", self.q, "--retry-errors", "--limit", "0")
        items = si.load_queue(self.q)
        self.assertEqual([i["status"] for i in items], ["fetched", "fetched"])
        self.assertNotIn("error", items[0])


class ListDigest(Base):
    def setUp(self):
        super().setUp()
        si.add_records(self.q, [("https://github.com/o/r", "repo note"), ("https://x.com/u/status/1", "")],
                       ["t1"])
        items = si.load_queue(self.q)
        items[0].update(status="fetched", title="o/r", excerpt="Readme line",
                        meta={"description": "desc", "stars": 3, "files": ["a.py"]})
        si.save_queue(self.q, items)

    def test_list_table_and_json(self):
        rc, out, _ = self.run_cli("list", "--queue", self.q)
        self.assertIn("2 item(s)", out)
        rc, out, _ = self.run_cli("list", "--queue", self.q, "--status", "fetched", "--json")
        self.assertEqual([i["title"] for i in json.loads(out)], ["o/r"])

    def test_digest(self):
        out_path = os.path.join(self.tmp.name, "d", "digest.md")
        rc, out, _ = self.run_cli("digest", "--queue", self.q, "--out", out_path)
        text = read(out_path)
        self.assertIn("## [o/r](https://github.com/o/r)", text)
        self.assertIn("stars: 3", text)
        self.assertIn("> Readme line", text)
        self.assertNotIn("x.com", text)
        rc, out, _ = self.run_cli("digest", "--queue", self.q, "--status", "all")
        self.assertIn("x.com/u/status/1", out)

    def test_atomic_save_leaves_no_temp_files(self):
        self.assertEqual(sorted(os.listdir(self.tmp.name)), ["queue.jsonl"])


class RatchetCompliance(unittest.TestCase):
    """Mirror the repo's .maintain-ratchet.json regexes over this tool's files."""

    def ratchet(self):
        path = os.path.join(REPO, ".maintain-ratchet.json")
        if not os.path.exists(path):
            self.skipTest("no .maintain-ratchet.json above this tool")
        return json.loads(read(path))["metrics"]

    def files(self):
        return [os.path.join(HERE, f) for f in sorted(os.listdir(HERE))
                if os.path.isfile(os.path.join(HERE, f)) and not f.endswith(".pyc")]

    def test_no_excuse_words_in_non_test_files(self):
        m = self.ratchet()["tools_excuse_text"]
        rx = re.compile(m["pattern"], re.I if m.get("ignore_case") else 0)
        for f in self.files():
            if os.path.basename(f).startswith("test_"):
                continue
            self.assertEqual(rx.findall(read(f)), [], f)

    def test_no_personal_path_leaks(self):
        m = self.ratchet()["personal_path_leaks"]
        rx = re.compile(m["pattern"], re.I if m.get("ignore_case") else 0)
        for f in self.files():
            self.assertEqual(rx.findall(read(f)), [], f)


if __name__ == "__main__":
    unittest.main()
