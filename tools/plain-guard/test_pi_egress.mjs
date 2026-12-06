// Run: node --test tools/plain-guard/test_pi_egress.mjs
// pi-egress.ts glossMarkdown/loadTerms, imported directly (Node strips the TypeScript types).
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { glossMarkdown, loadTerms, TERMS_PATH } from "./pi-egress.ts";

const TERMS = [
  { pattern: "\\bLQA\\b", label: "LQA", plain: "automated rule check" },
  { pattern: "\\bWCT\\b", label: "WCT", plain: "Witch Cult Translations (fan human reference)" },
];

test("first use is glossed", () => {
  assert.equal(glossMarkdown("Run LQA now.", TERMS), "Run LQA (automated rule check) now.");
});

test("second use in the same message is untouched", () => {
  assert.equal(
    glossMarkdown("LQA first, then LQA again.", TERMS),
    "LQA (automated rule check) first, then LQA again.",
  );
});

test("several terms each glossed once", () => {
  assert.equal(
    glossMarkdown("WCT vs LQA; WCT and LQA.", TERMS),
    "WCT (Witch Cult Translations (fan human reference)) vs LQA (automated rule check); WCT and LQA.",
  );
});

test("already glossed use is left alone and counts as seen", () => {
  const md = "LQA (rule check) passed. LQA failed later.";
  assert.equal(glossMarkdown(md, TERMS), md);
});

test("fenced code block untouched; first prose use after it is glossed", () => {
  const md = "```\nrun LQA here\n```\nThen LQA.";
  assert.equal(glossMarkdown(md, TERMS), "```\nrun LQA here\n```\nThen LQA (automated rule check).");
});

test("unclosed fence (streaming) is protected to the end", () => {
  const md = "Text.\n```\nLQA inside";
  assert.equal(glossMarkdown(md, TERMS), md);
});

test("four-backtick fence containing three-backtick line stays protected", () => {
  const md = "````markdown\n```\nLQA inner\n```\nLQA still fenced\n````\nThen LQA.";
  assert.equal(
    glossMarkdown(md, TERMS),
    "````markdown\n```\nLQA inner\n```\nLQA still fenced\n````\nThen LQA (automated rule check).",
  );
});

test("inline code untouched", () => {
  assert.equal(glossMarkdown("Use `LQA` then LQA.", TERMS), "Use `LQA` then LQA (automated rule check).");
});

test("markdown links and bare URLs untouched", () => {
  const md = "See [LQA docs](https://x.example/LQA) and https://y.example/WCT/page.";
  assert.equal(glossMarkdown(md, TERMS), md);
});

test("word boundary respected", () => {
  assert.equal(glossMarkdown("LQAX is not a term.", TERMS), "LQAX is not a term.");
});

test("bad pattern skipped, empty input passes", () => {
  assert.equal(glossMarkdown("LQA", [{ pattern: "(", plain: "x" }, ...TERMS]), "LQA (automated rule check)");
  assert.equal(glossMarkdown("", TERMS), "");
  assert.equal(glossMarkdown("LQA", []), "LQA");
});

test("real terms.json loads and glosses", () => {
  const terms = loadTerms();
  assert.ok(terms.length >= 5, `terms from ${TERMS_PATH}`);
  assert.ok(terms.every((t) => typeof t.pattern === "string" && typeof t.plain === "string"));
  const out = glossMarkdown("The MELT pass and Rung 1 check.", terms);
  assert.match(out, /MELT \(2-pass source-checked line edit\)/);
  assert.match(out, /Rung 1 \(rule check \/ English craft pre-filter \/ bilingual audit\)/);
});

test("loadTerms reloads when mtime changes and survives a missing file", () => {
  const dir = mkdtempSync(join(tmpdir(), "pi-egress-test-"));
  try {
    const p = join(dir, "terms.json");
    writeFileSync(p, JSON.stringify({ terms: [{ pattern: "A", plain: "one" }] }));
    utimesSync(p, 1000, 1000);
    assert.equal(loadTerms(p)[0].plain, "one");
    writeFileSync(p, JSON.stringify({ terms: [{ pattern: "A", plain: "two" }] }));
    utimesSync(p, 2000, 2000);
    assert.equal(loadTerms(p)[0].plain, "two");
    assert.deepEqual(loadTerms(join(dir, "absent.json")), []);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
