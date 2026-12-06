// Run: node --test tools/plain-guard/test_pi_egress.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { glossMarkdown, loadTerms } from "./pi-egress.ts";

const TERMS = [
  { pattern: "\\bQAC\\b", label: "QAC", plain: "automated rule check" },
  { pattern: "\\bREFX\\b", label: "REFX", plain: "human reference baseline" },
];

test("first use is glossed", () => {
  assert.equal(glossMarkdown("Run QAC now.", TERMS), "Run QAC (automated rule check) now.");
});

test("second use in the same message is untouched", () => {
  assert.equal(
    glossMarkdown("QAC first, then QAC again.", TERMS),
    "QAC (automated rule check) first, then QAC again.",
  );
});

test("several terms each glossed once", () => {
  assert.equal(
    glossMarkdown("REFX vs QAC; REFX and QAC.", TERMS),
    "REFX (human reference baseline) vs QAC (automated rule check); REFX and QAC.",
  );
});

test("already glossed use is left alone and counts as seen", () => {
  const md = "QAC (rule check) passed. QAC failed later.";
  assert.equal(glossMarkdown(md, TERMS), md);
});

test("fenced code block untouched; first prose use after it is glossed", () => {
  const md = "```\nrun QAC here\n```\nThen QAC.";
  assert.equal(glossMarkdown(md, TERMS), "```\nrun QAC here\n```\nThen QAC (automated rule check).");
});

test("unclosed fence (streaming) is protected to the end", () => {
  const md = "Text.\n```\nQAC inside";
  assert.equal(glossMarkdown(md, TERMS), md);
});

test("four-backtick fence containing three-backtick line stays protected", () => {
  const md = "````markdown\n```\nQAC inner\n```\nQAC still fenced\n````\nThen QAC.";
  assert.equal(
    glossMarkdown(md, TERMS),
    "````markdown\n```\nQAC inner\n```\nQAC still fenced\n````\nThen QAC (automated rule check).",
  );
});

test("inline code untouched", () => {
  assert.equal(glossMarkdown("Use `QAC` then QAC.", TERMS), "Use `QAC` then QAC (automated rule check).");
});

test("markdown links and bare URLs untouched", () => {
  const md = "See [QAC docs](https://x.example/QAC) and https://y.example/REFX/page.";
  assert.equal(glossMarkdown(md, TERMS), md);
});

test("word boundary respected", () => {
  assert.equal(glossMarkdown("QACX is not a term.", TERMS), "QACX is not a term.");
});

test("bad pattern skipped, empty input passes", () => {
  assert.equal(glossMarkdown("QAC", [{ pattern: "(", plain: "x" }, ...TERMS]), "QAC (automated rule check)");
  assert.equal(glossMarkdown("", TERMS), "");
  assert.equal(glossMarkdown("QAC", []), "QAC");
});

test("loadTerms reads policy.json jargon_terms, reloads on mtime change, and survives missing file", () => {
  const dir = mkdtempSync(join(tmpdir(), "pi-egress-test-"));
  try {
    const p = join(dir, "policy.json");
    writeFileSync(p, JSON.stringify({ jargon_terms: [{ pattern: "\\bA\\b", plain: "one" }] }));
    utimesSync(p, 1000, 1000);
    assert.equal(loadTerms(p)[0].plain, "one");
    writeFileSync(p, JSON.stringify({ jargon_terms: [{ pattern: "\\bA\\b", plain: "two" }] }));
    utimesSync(p, 2000, 2000);
    assert.equal(loadTerms(p)[0].plain, "two");
    assert.deepEqual(loadTerms(join(dir, "absent.json")), []);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
