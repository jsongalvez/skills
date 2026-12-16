/**
 * pi-policy: thin Pi extension forwarding session/prompt/tool/stop events to
 * runtime/policy_engine.py, injecting intake and repeat-failure cues via
 * before_agent_start, and applying zero-LLM display-only jargon glossing from
 * ~/.config/skills/policy.json.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { execFileSync } from "node:child_process";
import { readFileSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ENGINE_PY = join(dirname(fileURLToPath(import.meta.url)), "..", "policy_engine.py");

export type TermEntry = { pattern: string; label?: string; plain: string };

let termsCache: { path: string; mtimeMs: number; terms: TermEntry[] } | undefined;

function policyConfigPath(): string {
  return process.env.SKILLS_POLICY_CONFIG || join(homedir(), ".config", "skills", "policy.json");
}

export function loadConfiguredTerms(path: string = policyConfigPath()): TermEntry[] {
  try {
    const mtimeMs = statSync(path).mtimeMs;
    if (termsCache && termsCache.path === path && termsCache.mtimeMs === mtimeMs) {
      return termsCache.terms;
    }
    const raw = JSON.parse(readFileSync(path, "utf8"));
    const list = Array.isArray(raw?.jargon_terms) ? raw.jargon_terms : [];
    const terms: TermEntry[] = list.filter(
      (t: any) => typeof t?.pattern === "string" && typeof t?.plain === "string",
    );
    termsCache = { path, mtimeMs, terms };
    return terms;
  } catch {
    return termsCache && termsCache.path === path ? termsCache.terms : [];
  }
}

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

function skipped(): boolean {
  return process.env.SKILLS_POLICY_BYPASS === "1";
}

function sessionId(ctx: any): string {
  try {
    return String(ctx?.sessionManager?.getSessionId?.() ?? "unknown");
  } catch {
    return "unknown";
  }
}

function contextTokens(ctx: any): number {
  try {
    const n = Number(ctx?.getContextUsage?.()?.tokens);
    return Number.isFinite(n) && n > 0 ? Math.floor(n) : 0;
  } catch {
    return 0;
  }
}

function sessionFile(ctx: any): string {
  try {
    const f = ctx?.sessionManager?.getSessionFile?.();
    return typeof f === "string" ? f : "";
  } catch {
    return "";
  }
}

function callEngine(subcmd: string, payload: Record<string, unknown>): Record<string, any> {
  try {
    const out = execFileSync("python3", [ENGINE_PY, subcmd], {
      input: JSON.stringify(payload),
      encoding: "utf8",
      timeout: 4000,
    });
    const parsed = out.trim() ? JSON.parse(out) : {};
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

export default function (pi: ExtensionAPI) {
  let pendingCues: string[] = [];
  let stopContinuation = false;

  if (typeof (pi as any).registerMarkdownTransformer === "function") {
    (pi as any).registerMarkdownTransformer(
      (md: string) => glossMarkdown(md, loadConfiguredTerms()),
      { messageTypes: ["assistant"] },
    );
  }

  pi.on("session_start", async (_event: any, ctx: any) => {
    pendingCues = [];
    stopContinuation = false;
    if (skipped()) return;
    const res = callEngine("pi-session-start", {
      session_id: sessionId(ctx),
      cwd: ctx?.cwd ?? process.cwd(),
    });
    if (typeof res.context === "string" && res.context.trim()) {
      pendingCues.push(res.context.trim());
    }
  });

  pi.on("input", (event: any, ctx: any) => {
    stopContinuation = false;
    if (!skipped()) {
      const res = callEngine("pi-input", {
        session_id: sessionId(ctx),
        cwd: ctx?.cwd ?? process.cwd(),
        prompt: event?.text ?? "",
      });
      if (typeof res.context === "string" && res.context.trim()) {
        pendingCues.push(res.context.trim());
      }
    }
    return { action: "continue" };
  });

  pi.on("before_agent_start", async (event: any) => {
    if (!pendingCues.length || event?.messageType !== "user") return;
    const content = pendingCues.join("\n");
    pendingCues = [];
    return {
      message: {
        customType: "skills-policy-cue",
        content,
        display: false,
      },
    };
  });

  pi.on("tool_call", (event: any, ctx: any) => {
    if (skipped()) return undefined;
    const res = callEngine("pi-tool", {
      session_id: sessionId(ctx),
      cwd: ctx?.cwd ?? process.cwd(),
      untrusted: event?.untrusted === true || event?.trust === "untrusted",
      tool_name: event?.toolName,
      tool_input: event?.input ?? {},
    });
    if (res.block === true) {
      return { block: true, reason: String(res.reason ?? "policy-engine: blocked") };
    }
    return undefined;
  });

  pi.on("tool_result", (event: any, ctx: any) => {
    if (skipped()) return undefined;
    const res = callEngine("pi-post-tool", {
      session_id: sessionId(ctx),
      cwd: ctx?.cwd ?? process.cwd(),
      tool_name: event?.toolName,
      tool_input: event?.input ?? {},
      is_error: Boolean(event?.isError),
      result: event?.result ?? event?.output ?? "",
      context_tokens: contextTokens(ctx),
      transcript_path: sessionFile(ctx),
    });
    if (typeof res.context === "string" && res.context.trim()) {
      const content = res.context.trim();
      if (typeof (pi as any).sendMessage === "function") {
        (pi as any).sendMessage(
          { customType: "skills-policy-cue", content, display: false },
          { deliverAs: "steer" },
        );
      } else {
        pendingCues.push(content);
      }
    }
    return undefined;
  });

  pi.on("agent_end", (event: any, ctx: any) => {
    if (skipped()) return;
    const res = callEngine("pi-stop", {
      session_id: sessionId(ctx),
      cwd: ctx?.cwd ?? process.cwd(),
      reply: event?.lastAssistantMessage ?? "",
      context_tokens: contextTokens(ctx),
      transcript_path: sessionFile(ctx),
      continuation_active: stopContinuation,
    });
    if (res.continue === true && Array.isArray(res.reasons) && res.reasons.length) {
      const content = res.reasons.map((r: unknown) => String(r)).join("\n").trim();
      if (content) {
        if (typeof (pi as any).sendMessage === "function" && !stopContinuation) {
          stopContinuation = true;
          (pi as any).sendMessage(
            { customType: "skills-policy-stop", content, display: false },
            { triggerTurn: true },
          );
        } else {
          pendingCues.push(content);
        }
      }
    }
  });
}
