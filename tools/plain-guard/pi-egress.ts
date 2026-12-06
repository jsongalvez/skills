/**
 * pi-egress: gloss first-use jargon in assistant messages before Pi shows them.
 *
 * plain_guard.py checks a finished report against terms.json; this extension uses the same list
 * (one home: terms.json next to this file) to add the plain meaning on screen, so the owner never
 * meets a bare acronym. Display only: the session and model context keep the original text, and
 * no model is called. On the first use of a term in a message, `LQA` becomes `LQA (automated rule
 * check)`; later uses, uses already followed by ` (`, code, links and URLs are left alone.
 * Tests: node --test tools/plain-guard/test_pi_egress.mjs
 * Install: list this file under `extensions` in ~/.pi/agent/settings.json, then /reload.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export type TermEntry = { pattern: string; label?: string; plain: string };

export const TERMS_PATH = join(dirname(fileURLToPath(import.meta.url)), "terms.json");

let cache: { path: string; mtimeMs: number; terms: TermEntry[] } | undefined;

/** Read the `terms` list from terms.json, re-reading only when the file's mtime changes. */
export function loadTerms(path: string = TERMS_PATH): TermEntry[] {
  try {
    const mtimeMs = statSync(path).mtimeMs;
    if (cache && cache.path === path && cache.mtimeMs === mtimeMs) return cache.terms;
    const raw = JSON.parse(readFileSync(path, "utf8"));
    const terms: TermEntry[] = Array.isArray(raw?.terms)
      ? raw.terms.filter((t: any) => typeof t?.pattern === "string" && typeof t?.plain === "string")
      : [];
    cache = { path, mtimeMs, terms };
    return terms;
  } catch {
    return cache && cache.path === path ? cache.terms : [];
  }
}

// Inline protected spans outside fenced blocks: inline code, markdown links, bare URLs.
const INLINE_PROTECTED = /`[^`\n]*`|!?\[[^\]\n]*\]\([^)\n]*\)|https?:\/\/[^\s<>)\]]+/g;
const OPEN_FENCE = /^ {0,3}(`{3,}|~{3,})(.*)$/;

type Span = { start: number; end: number };

function nonFencedSpans(md: string): Span[] {
  const spans: Span[] = [];
  let pos = 0;
  let openStart = 0;
  let fenceChar = "";
  let fenceLen = 0;
  while (pos < md.length) {
    const nl = md.indexOf("\n", pos);
    const lineEnd = nl === -1 ? md.length : nl;
    const nextPos = nl === -1 ? md.length : nl + 1;
    const line = md.slice(pos, lineEnd).replace(/\r$/, "");
    if (!fenceChar) {
      const m = OPEN_FENCE.exec(line);
      if (m && !(m[1][0] === "`" && m[2].includes("`"))) {
        if (pos > openStart) spans.push({ start: openStart, end: pos });
        fenceChar = m[1][0];
        fenceLen = m[1].length;
      }
    } else {
      const closeRe = new RegExp(`^ {0,3}${fenceChar}{${fenceLen},}[ \\t]*$`);
      if (closeRe.test(line)) {
        fenceChar = "";
        fenceLen = 0;
        openStart = nextPos;
      }
    }
    pos = nextPos;
  }
  if (!fenceChar && openStart < md.length) spans.push({ start: openStart, end: md.length });
  return spans;
}

function proseSpans(md: string): Span[] {
  const spans: Span[] = [];
  for (const chunk of nonFencedSpans(md)) {
    const slice = md.slice(chunk.start, chunk.end);
    let last = 0;
    for (const m of slice.matchAll(INLINE_PROTECTED)) {
      const start = m.index ?? 0;
      if (start > last) spans.push({ start: chunk.start + last, end: chunk.start + start });
      last = start + m[0].length;
    }
    if (last < slice.length) spans.push({ start: chunk.start + last, end: chunk.end });
  }
  return spans;
}

/** Add `(plain)` after the first prose use of each term; everything else is returned unchanged. */
export function glossMarkdown(markdown: string, terms: TermEntry[]): string {
  if (!markdown || !terms?.length) return markdown;
  const spans = proseSpans(markdown);
  const inserts: { at: number; text: string }[] = [];
  const taken: Span[] = [];
  for (const term of terms) {
    let re: RegExp;
    try {
      re = new RegExp(term.pattern, "g");
    } catch {
      continue;
    }
    let found = false;
    for (const span of spans) {
      const prose = markdown.slice(span.start, span.end);
      re.lastIndex = 0;
      let m: RegExpExecArray | null;
      while ((m = re.exec(prose)) !== null) {
        if (m[0].length === 0) {
          re.lastIndex++;
          continue;
        }
        const start = span.start + m.index;
        const end = start + m[0].length;
        if (taken.some((t) => start < t.end && end > t.start)) continue;
        taken.push({ start, end });
        if (!markdown.startsWith(" (", end)) inserts.push({ at: end, text: ` (${term.plain})` });
        found = true;
        break;
      }
      if (found) break;
    }
  }
  if (!inserts.length) return markdown;
  inserts.sort((a, b) => b.at - a.at);
  let out = markdown;
  for (const ins of inserts) out = out.slice(0, ins.at) + ins.text + out.slice(ins.at);
  return out;
}

export default function (pi: ExtensionAPI) {
  pi.registerMarkdownTransformer((md: string) => glossMarkdown(md, loadTerms()), {
    messageTypes: ["assistant"],
  });
}
