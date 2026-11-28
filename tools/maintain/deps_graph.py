#!/usr/bin/env python3
"""Polyglot static dependency-graph & Design Structure Matrix (DSM) analyzer.

Stdlib Python only; zero external dependencies. Inspects Python, JS/TS/Svelte,
Kotlin/Java, and Go source trees to report:
  - Axiomatic / DSM verdict: DIAGONAL (uncoupled), LOWER-TRIANGULAR (acyclic DAG),
    or COUPLED (cyclic strongly connected components)
  - Exact Tarjan SCC cycles, cycle edges, and minimal tear-edge candidates
  - Topological layers for acyclic graphs
  - Declarative forbidden cross-layer import violations (`forbid` globs)

Used standalone via `skills-maintain graph` and declaratively by `ratchet.py`
(`import_cycles` and `forbidden_imports` metrics in `.maintain-ratchet.json`).
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import os
import re
import sys
from collections import defaultdict, deque

PY_EXTS = (".py",)
JS_EXTS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".svelte")
JVM_EXTS = (".kt", ".java")
GO_EXTS = (".go",)

JS_IMPORT_RE = re.compile(
    r"""(?:(?:import|export)\s+(?:[^'"]*?\s+from\s+)?|import\s*\(|require\s*\()\s*['"]([^'"]+)['"]""",
    re.S,
)
JVM_PKG_RE = re.compile(r"^\s*package\s+([\w.]+)", re.M)
JVM_IMP_RE = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)", re.M)
GO_MOD_RE = re.compile(r"^\s*module\s+(\S+)", re.M)
GO_SINGLE_IMP_RE = re.compile(r'^\s*import\s+(?:[\w._]+\s+)?"([^"]+)"', re.M)
GO_BLOCK_IMP_RE = re.compile(r"^\s*import\s*\((.*?)\)", re.M | re.S)
GO_QUOTED_RE = re.compile(r'"([^"]+)"')
C_COMMENT_RE = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SVELTE_SCRIPT_RE = re.compile(r"<script\b[^>]*>(.*?)</script>", re.I | re.S)


class DirFileSource:
    """Plain filesystem reader matching ratchet.TreeReader's minimal interface."""

    def __init__(self, root: str):
        self.root = os.path.abspath(root)
        self._files: list[str] | None = None

    def files(self) -> list[str]:
        if self._files is None:
            skip = {".git", "node_modules", ".venv", "venv", "__pycache__", "build", "dist", "target", ".svelte-kit"}
            found: list[str] = []
            for dp, dns, fns in os.walk(self.root):
                dns[:] = sorted(d for d in dns if d not in skip)
                for fn in sorted(fns):
                    rel = os.path.relpath(os.path.join(dp, fn), self.root).replace(os.sep, "/")
                    found.append(rel)
            self._files = found
        return self._files

    def read(self, relpath: str) -> str:
        full = os.path.join(self.root, relpath)
        try:
            with open(full, encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError:
            return ""


def _strip_c_comments(text: str) -> str:
    return C_COMMENT_RE.sub("", text)


def _match_any(value: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(value, pat) for pat in patterns)


def _norm_subpath(subpath: str | None) -> str:
    if not subpath or subpath in (".", "./"):
        return ""
    return subpath.strip("/").replace("\\", "/")


def _scoped_files(source, subpath: str, excludes: list[str]) -> list[str]:
    prefix = f"{subpath}/" if subpath else ""
    out: list[str] = []
    for rel in source.files():
        norm = rel.replace("\\", "/")
        if prefix and not norm.startswith(prefix):
            continue
        inner = norm[len(prefix):] if prefix else norm
        if excludes and (_match_any(norm, excludes) or _match_any(inner, excludes)):
            continue
        out.append(norm)
    return out


def detect_lang(files: list[str]) -> str:
    counts = {
        "python": sum(1 for f in files if f.endswith(PY_EXTS)),
        "js": sum(1 for f in files if f.endswith(JS_EXTS)),
        "kotlin": sum(1 for f in files if f.endswith(JVM_EXTS)),
        "go": sum(1 for f in files if f.endswith(GO_EXTS)),
    }
    best_lang, best_n = max(counts.items(), key=lambda kv: kv[1])
    return best_lang if best_n > 0 else "python"


def _is_type_checking_if(node: ast.If) -> bool:
    test = node.test
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    if isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING":
        return True
    return False


def _collect_py_import_nodes(
    stmts: list[ast.stmt],
    top_level_only: bool,
    include_type_checking: bool,
) -> list[ast.AST]:
    found: list[ast.AST] = []
    for stmt in stmts:
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            found.append(stmt)
        elif isinstance(stmt, ast.If):
            if not include_type_checking and _is_type_checking_if(stmt):
                continue
            found.extend(_collect_py_import_nodes(stmt.body, top_level_only, include_type_checking))
            found.extend(_collect_py_import_nodes(stmt.orelse, top_level_only, include_type_checking))
        elif isinstance(stmt, ast.Try):
            found.extend(_collect_py_import_nodes(stmt.body, top_level_only, include_type_checking))
            for h in stmt.handlers:
                found.extend(_collect_py_import_nodes(h.body, top_level_only, include_type_checking))
            found.extend(_collect_py_import_nodes(stmt.orelse, top_level_only, include_type_checking))
            found.extend(_collect_py_import_nodes(stmt.finalbody, top_level_only, include_type_checking))
        elif not top_level_only:
            for child in ast.iter_child_nodes(stmt):
                if isinstance(child, (ast.Import, ast.ImportFrom)):
                    found.append(child)
                elif isinstance(child, ast.stmt):
                    found.extend(_collect_py_import_nodes([child], False, include_type_checking))
    return found


def _build_python_graph(
    source,
    files: list[str],
    subpath: str,
    excludes: list[str],
    package_prefix: str | None,
    top_level_only: bool,
    include_type_checking: bool,
) -> dict[str, set[str]]:
    py_files = [f for f in files if f.endswith(PY_EXTS)]
    prefix = f"{subpath}/" if subpath else ""
    pkg_base = package_prefix.strip(".") if package_prefix else ""
    if not pkg_base and subpath and any(f == f"{subpath}/__init__.py" for f in py_files):
        pkg_base = subpath.rsplit("/", 1)[-1]

    mods: dict[str, str] = {}
    is_pkg: dict[str, bool] = {}
    for rel in py_files:
        inner = rel[len(prefix):] if prefix else rel
        mod = inner[:-3].replace("/", ".")
        pkg_flag = mod.endswith(".__init__") or mod == "__init__"
        if mod == "__init__":
            mod = pkg_base or "__init__"
        elif mod.endswith(".__init__"):
            mod = mod[:-9]
            if pkg_base:
                mod = f"{pkg_base}.{mod}"
        elif pkg_base:
            mod = f"{pkg_base}.{mod}"
        if excludes and _match_any(mod, excludes):
            continue
        mods[mod] = rel
        is_pkg[mod] = pkg_flag

    graph: dict[str, set[str]] = {m: set() for m in mods}
    for mod, rel in mods.items():
        try:
            tree = ast.parse(source.read(rel))
        except SyntaxError:
            continue
        nodes = _collect_py_import_nodes(tree.body, top_level_only, include_type_checking)
        for node in nodes:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.name
                    if name in mods and name != mod:
                        graph[mod].add(name)
                    else:
                        parts = name.split(".")
                        while len(parts) > 1:
                            parts.pop()
                            cand = ".".join(parts)
                            if cand in mods and cand != mod:
                                graph[mod].add(cand)
                                break
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level > 0:
                    pkg_parts = mod.split(".") if is_pkg[mod] else mod.split(".")[:-1]
                    up = node.level - 1
                    anchor = pkg_parts[: len(pkg_parts) - up] if up <= len(pkg_parts) else []
                    cand = ".".join(anchor + ([base] if base else []))
                else:
                    cand = base
                if cand in mods and cand != mod:
                    graph[mod].add(cand)
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    sub = f"{cand}.{alias.name}" if cand else alias.name
                    if sub in mods and sub != mod:
                        graph[mod].add(sub)
    return graph


def _build_js_graph(source, files: list[str], subpath: str, excludes: list[str]) -> dict[str, set[str]]:
    js_files = [f for f in files if f.endswith(JS_EXTS)]
    prefix = f"{subpath}/" if subpath else ""
    nodes: dict[str, str] = {}
    for rel in js_files:
        inner = rel[len(prefix):] if prefix else rel
        if excludes and _match_any(inner, excludes):
            continue
        nodes[inner] = rel

    graph: dict[str, set[str]] = {n: set() for n in nodes}
    cand_exts = ("", ".ts", ".svelte.ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".svelte")
    index_exts = ("/index.ts", "/index.tsx", "/index.js", "/index.jsx", "/index.mjs")

    for inner, rel in nodes.items():
        text = source.read(rel)
        if inner.endswith(".svelte"):
            text = HTML_COMMENT_RE.sub("", text)
            blocks = SVELTE_SCRIPT_RE.findall(text)
            text = "\n".join(blocks)
        text = _strip_c_comments(text)
        cur_dir = os.path.dirname(inner)
        for m in JS_IMPORT_RE.finditer(text):
            spec = m.group(1).strip()
            if not spec.startswith("."):
                continue
            raw = os.path.normpath(os.path.join(cur_dir, spec)).replace("\\", "/")
            if raw.startswith("./"):
                raw = raw[2:]
            base_no_js = raw[:-3] if raw.endswith(".js") else raw
            resolved = None
            for stem in (raw, base_no_js):
                for ext in cand_exts + index_exts:
                    c = stem + ext
                    if c in nodes and c != inner:
                        resolved = c
                        break
                if resolved:
                    break
            if resolved:
                graph[inner].add(resolved)
    return graph


def _common_pkg_prefix(pkgs: set[str]) -> str:
    if len(pkgs) <= 1:
        return ""
    split_pkgs = [p.split(".") for p in sorted(pkgs)]
    common: list[str] = []
    for segs in zip(*split_pkgs):
        if len(set(segs)) == 1:
            common.append(segs[0])
        else:
            break
    return ".".join(common)


def _build_jvm_graph(
    source,
    files: list[str],
    excludes: list[str],
    package_prefix: str | None,
) -> dict[str, set[str]]:
    jvm_files = [f for f in files if f.endswith(JVM_EXTS)]
    parsed: list[tuple[str, list[str]]] = []
    raw_pkgs: set[str] = set()
    for rel in jvm_files:
        text = _strip_c_comments(source.read(rel))
        pm = JVM_PKG_RE.search(text)
        if not pm:
            continue
        pkg = pm.group(1)
        raw_pkgs.add(pkg)
        imps = [im.group(1) for im in JVM_IMP_RE.finditer(text)]
        parsed.append((pkg, imps))

    root_prefix = package_prefix.strip(".") if package_prefix else _common_pkg_prefix(raw_pkgs)
    strip_head = f"{root_prefix}." if root_prefix else ""

    def norm_pkg(p: str) -> str:
        return p[len(strip_head):] if strip_head and p.startswith(strip_head) else p

    kept_pkgs = {norm_pkg(p) for p in raw_pkgs}
    kept_pkgs = {p for p in kept_pkgs if not (excludes and _match_any(p, excludes))}
    graph: dict[str, set[str]] = {p: set() for p in kept_pkgs}

    for raw_pkg, imps in parsed:
        src = norm_pkg(raw_pkg)
        if src not in graph:
            continue
        for imp in imps:
            if root_prefix and not imp.startswith(root_prefix + "."):
                continue
            parts = imp.split(".")
            tparts = []
            for seg in parts:
                if seg and seg[0].isupper():
                    break
                tparts.append(seg)
            if not tparts:
                continue
            dst = norm_pkg(".".join(tparts))
            if dst in graph and dst != src:
                graph[src].add(dst)
    return graph


def _find_go_module(source, subpath: str) -> str:
    candidates = []
    if subpath:
        parts = subpath.split("/")
        for i in range(len(parts), 0, -1):
            candidates.append("/".join(parts[:i]) + "/go.mod")
    candidates.append("go.mod")
    all_files = set(source.files())
    for c in candidates:
        if c in all_files:
            m = GO_MOD_RE.search(source.read(c))
            if m:
                return m.group(1).strip()
    return ""


def _build_go_graph(
    source,
    files: list[str],
    subpath: str,
    excludes: list[str],
    package_prefix: str | None,
) -> dict[str, set[str]]:
    go_files = [f for f in files if f.endswith(GO_EXTS) and not f.endswith("_test.go")]
    mod_path = package_prefix or _find_go_module(source, subpath)
    pkg_files: dict[str, list[str]] = defaultdict(list)
    for rel in go_files:
        pkg = os.path.dirname(rel) or "."
        if excludes and _match_any(pkg, excludes):
            continue
        pkg_files[pkg].append(rel)

    graph: dict[str, set[str]] = {p: set() for p in pkg_files}
    mod_head = f"{mod_path}/" if mod_path else ""
    for pkg, rels in pkg_files.items():
        for rel in rels:
            text = _strip_c_comments(source.read(rel))
            imports = GO_SINGLE_IMP_RE.findall(text)
            for block in GO_BLOCK_IMP_RE.findall(text):
                imports.extend(GO_QUOTED_RE.findall(block))
            for imp in imports:
                if mod_head and imp.startswith(mod_head):
                    target = imp[len(mod_head):]
                    if target in graph and target != pkg:
                        graph[pkg].add(target)
                elif imp == mod_path and "." in graph and "." != pkg:
                    graph[pkg].add(".")
    return graph


def find_sccs(graph: dict[str, set[str]]) -> list[list[str]]:
    """Return sorted cyclic strongly connected components (Tarjan, iterative-safe)."""
    index = 0
    stack: list[str] = []
    on_stack: set[str] = set()
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    sccs: list[list[str]] = []

    def strongconnect(start: str) -> None:
        nonlocal index
        call_stack: list[tuple[str, list[str], int]] = [(start, sorted(graph.get(start, ())), 0)]
        indices[start] = lowlink[start] = index
        index += 1
        stack.append(start)
        on_stack.add(start)

        while call_stack:
            v, nbrs, pos = call_stack[-1]
            if pos < len(nbrs):
                call_stack[-1] = (v, nbrs, pos + 1)
                w = nbrs[pos]
                if w not in indices:
                    indices[w] = lowlink[w] = index
                    index += 1
                    stack.append(w)
                    on_stack.add(w)
                    call_stack.append((w, sorted(graph.get(w, ())), 0))
                elif w in on_stack:
                    lowlink[v] = min(lowlink[v], indices[w])
            else:
                call_stack.pop()
                if call_stack:
                    parent = call_stack[-1][0]
                    lowlink[parent] = min(lowlink[parent], lowlink[v])
                if lowlink[v] == indices[v]:
                    comp: list[str] = []
                    while True:
                        w = stack.pop()
                        on_stack.remove(w)
                        comp.append(w)
                        if w == v:
                            break
                    if len(comp) > 1 or (len(comp) == 1 and comp[0] in graph.get(comp[0], ())):
                        sccs.append(sorted(comp))

    for v in sorted(graph):
        if v not in indices:
            strongconnect(v)
    return sorted(sccs, key=lambda c: (-len(c), c[0]))


def topological_layers(graph: dict[str, set[str]]) -> list[list[str]]:
    """Return DAG dependency layers (layer 0 = leaves with zero outgoing internal deps)."""
    out_deg = {u: len(vs) for u, vs in graph.items()}
    rev: dict[str, set[str]] = {u: set() for u in graph}
    for u, vs in graph.items():
        for v in vs:
            if v in rev:
                rev[v].add(u)
    q = deque(sorted(u for u, d in out_deg.items() if d == 0))
    layers: list[list[str]] = []
    seen = 0
    while q:
        layer = sorted(q)
        layers.append(layer)
        next_q: list[str] = []
        for u in layer:
            seen += 1
            for caller in rev[u]:
                out_deg[caller] -= 1
                if out_deg[caller] == 0:
                    next_q.append(caller)
        q = deque(sorted(next_q))
    return layers if seen == len(graph) else []


def analyze(
    source,
    subpath: str = "",
    lang: str = "auto",
    excludes: list[str] | None = None,
    package_prefix: str | None = None,
    forbid: list[tuple[str, str]] | None = None,
    top_level_only: bool = False,
    include_type_checking: bool = False,
) -> dict:
    sub = _norm_subpath(subpath)
    excl = list(excludes or [])
    files = _scoped_files(source, sub, excl)
    chosen_lang = detect_lang(files) if lang == "auto" else lang

    if chosen_lang == "python":
        graph = _build_python_graph(source, files, sub, excl, package_prefix, top_level_only, include_type_checking)
    elif chosen_lang == "js":
        graph = _build_js_graph(source, files, sub, excl)
    elif chosen_lang in ("kotlin", "java", "jvm"):
        graph = _build_jvm_graph(source, files, excl, package_prefix)
    elif chosen_lang == "go":
        graph = _build_go_graph(source, files, sub, excl, package_prefix)
    else:
        raise ValueError(f"unsupported graph language: {chosen_lang!r}")

    sccs = find_sccs(graph)
    scc_index = {node: i for i, comp in enumerate(sccs) for node in comp}
    cycle_edges: list[tuple[str, str]] = []
    for u in sorted(graph):
        for v in sorted(graph[u]):
            if u in scc_index and scc_index.get(v) == scc_index[u]:
                cycle_edges.append((u, v))

    # Rank tear-edge candidates: prioritize mutual pairs (direct 2-cycles), then lowest fan-out
    scc_out_deg = {u: sum(1 for v in graph[u] if scc_index.get(v) == scc_index.get(u)) for u in scc_index}
    scc_in_deg = defaultdict(int)
    for u, v in cycle_edges:
        scc_in_deg[v] += 1
    tear_candidates = sorted(
        cycle_edges,
        key=lambda e: (
            0 if e[0] in graph.get(e[1], ()) else 1,
            scc_out_deg[e[0]] + scc_in_deg[e[1]],
            e[0],
            e[1],
        ),
    )

    forbidden_hits: list[dict[str, str]] = []
    for src_pat, dst_pat in forbid or []:
        for u in sorted(graph):
            if not fnmatch.fnmatch(u, src_pat):
                continue
            for v in sorted(graph[u]):
                if fnmatch.fnmatch(v, dst_pat):
                    forbidden_hits.append({"from": u, "to": v, "rule": f"{src_pat} -> {dst_pat}"})

    edge_count = sum(len(vs) for vs in graph.values())
    if sccs:
        verdict = "COUPLED"
        layers: list[list[str]] = []
    elif edge_count == 0:
        verdict = "DIAGONAL"
        layers = [sorted(graph)] if graph else []
    else:
        verdict = "LOWER-TRIANGULAR"
        layers = topological_layers(graph)

    return {
        "lang": chosen_lang,
        "subpath": sub or ".",
        "verdict": verdict,
        "nodes": len(graph),
        "edges": edge_count,
        "sccs": sccs,
        "cycle_nodes": sum(len(c) for c in sccs),
        "cycle_edges": [[u, v] for u, v in cycle_edges],
        "tear_candidates": [[u, v] for u, v in tear_candidates[:15]],
        "layers": layers,
        "forbidden": forbidden_hits,
    }


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "root"


def discover_source_roots(source) -> list[dict]:
    """Detect multi-module source roots in a repo for starter cycle ratchets."""
    skip_dirs = {
        "vendor", "node_modules", ".venv", "venv", "dist", "build", "target",
        "tests", "test", "e2e", "docs", "evals", "examples", "fixtures",
    }
    tracked = [f.replace("\\", "/") for f in source.files()]
    non_test = [
        f for f in tracked
        if not any(part in skip_dirs for part in f.split("/")[:-1])
    ]

    candidates: list[tuple[str, str]] = []
    seen_subpaths: set[tuple[str, str]] = set()

    def add(subpath: str, lang: str) -> None:
        key = (subpath, lang)
        if key not in seen_subpaths:
            seen_subpaths.add(key)
            candidates.append(key)

    # 1. Python: src/<pkg>/__init__.py, else top-level <pkg>/__init__.py, else root if >=2 .py
    py_inits = [f for f in non_test if f.endswith("/__init__.py")]
    src_pkgs = sorted({"/".join(f.split("/")[:2]) for f in py_inits if f.startswith("src/") and len(f.split("/")) == 3})
    if src_pkgs:
        for sp in src_pkgs:
            add(sp, "python")
    else:
        top_pkgs = sorted({f.split("/")[0] for f in py_inits if len(f.split("/")) == 2})
        if top_pkgs:
            for sp in top_pkgs:
                add(sp, "python")
        elif sum(1 for f in non_test if f.endswith(PY_EXTS)) >= 2:
            add("", "python")

    # 2. JS/TS/Svelte: any .../src or src directory containing >=2 JS/TS/Svelte files
    js_src_counts: dict[str, int] = defaultdict(int)
    for f in non_test:
        if not f.endswith(JS_EXTS):
            continue
        parts = f.split("/")
        if "src" in parts[:-1]:
            idx = parts.index("src")
            js_src_counts["/".join(parts[: idx + 1])] += 1
    for sp, count in sorted(js_src_counts.items()):
        if count >= 2:
            add(sp, "js")

    # 3. Kotlin/Java: */src/main/{kotlin,java} or src/main/{kotlin,java}
    jvm_counts: dict[str, int] = defaultdict(int)
    for f in non_test:
        if not f.endswith(JVM_EXTS):
            continue
        m = re.match(r"^((?:.+/)?src/main/(?:kotlin|java))/", f)
        if m:
            jvm_counts[m.group(1)] += 1
    for sp, count in sorted(jvm_counts.items()):
        if count >= 2:
            add(sp, "kotlin")

    # 4. Go: directory containing go.mod
    for f in tracked:
        if f == "go.mod" or f.endswith("/go.mod"):
            sp = os.path.dirname(f)
            if not any(part in skip_dirs for part in sp.split("/") if part):
                add(sp, "go")

    roots: list[dict] = []
    used_names: set[str] = set()
    for subpath, lang in candidates:
        res = analyze(source, subpath=subpath, lang=lang)
        if res["nodes"] < 2:
            continue
        base_name = f"{_slug(subpath or lang)}_cycles"
        name = base_name
        n = 2
        while name in used_names:
            name = f"{base_name}_{n}"
            n += 1
        used_names.add(name)
        roots.append(
            {
                "name": name,
                "subpath": subpath,
                "lang": lang,
                "nodes": res["nodes"],
                "sccs": len(res["sccs"]),
                "cycle_edges": len(res["cycle_edges"]),
            }
        )
    return roots


def format_report(res: dict) -> str:
    lines = [
        f"Dependency matrix ({res['lang']}, {res['subpath']}): {res['verdict']}",
        f"Nodes: {res['nodes']} | Internal edges: {res['edges']} | "
        f"Cycles (SCCs): {len(res['sccs'])} ({res['cycle_nodes']} nodes, {len(res['cycle_edges'])} cycle edges)",
    ]
    if res["sccs"]:
        lines.append("\nStrongly connected components (cycles):")
        for i, comp in enumerate(res["sccs"], 1):
            lines.append(f"  {i}. ({len(comp)} nodes) " + " <-> ".join(comp))
        if res["tear_candidates"]:
            lines.append("\nTop DSM tear-edge candidates (break cycle here first):")
            for u, v in res["tear_candidates"][:10]:
                lines.append(f"  - {u} -> {v}")
    elif res["layers"]:
        lines.append(f"\nTopological layers (leaf -> top, {len(res['layers'])} layers):")
        for idx, layer in enumerate(res["layers"]):
            preview = ", ".join(layer[:8]) + (f" (+{len(layer) - 8} more)" if len(layer) > 8 else "")
            lines.append(f"  L{idx}: {preview}")
    if res["forbidden"]:
        lines.append(f"\nForbidden import violations ({len(res['forbidden'])}):")
        for hit in res["forbidden"]:
            lines.append(f"  - {hit['from']} -> {hit['to']} (rule: {hit['rule']})")
    return "\n".join(lines)


def _parse_forbid(raw_list: list[str]) -> list[tuple[str, str]]:
    rules: list[tuple[str, str]] = []
    for item in raw_list:
        if ":" not in item:
            raise ValueError(f"--forbid expects SRC_GLOB:DST_GLOB, got {item!r}")
        src, dst = item.split(":", 1)
        rules.append((src.strip(), dst.strip()))
    return rules


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="skills-maintain graph",
        description="Analyze module dependency graph & DSM coupling (DIAGONAL / LOWER-TRIANGULAR / COUPLED).",
    )
    ap.add_argument("target", nargs="?", default=".", help="repository or directory root (default: .)")
    ap.add_argument("--subpath", default="", help="subdirectory to scope analysis (e.g. src/app)")
    ap.add_argument("--lang", default="auto", choices=["auto", "python", "js", "kotlin", "java", "go"])
    ap.add_argument("--exclude", action="append", default=[], help="glob to exclude (repeatable)")
    ap.add_argument("--package-prefix", help="explicit root package or Go module prefix")
    ap.add_argument("--forbid", action="append", default=[], help="forbidden edge SRC_GLOB:DST_GLOB (repeatable)")
    ap.add_argument("--top-level-only", action="store_true", help="Python: inspect only top-level imports")
    ap.add_argument("--include-type-checking", action="store_true", help="Python: include TYPE_CHECKING blocks")
    ap.add_argument("--fail-on-cycles", action="store_true", help="exit 1 if any cycle exists")
    ap.add_argument("--fail-on-forbidden", action="store_true", help="exit 1 if any forbidden import exists")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    args = ap.parse_args(argv)

    source = DirFileSource(args.target)
    res = analyze(
        source,
        subpath=args.subpath,
        lang=args.lang,
        excludes=args.exclude,
        package_prefix=args.package_prefix,
        forbid=_parse_forbid(args.forbid),
        top_level_only=args.top_level_only,
        include_type_checking=args.include_type_checking,
    )
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(format_report(res))

    if (args.fail_on_cycles and res["sccs"]) or (args.fail_on_forbidden and res["forbidden"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
