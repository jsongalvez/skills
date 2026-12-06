#!/usr/bin/env node
// PreToolUse adapter: runs guard.ts's `check` and persisted per-session `trackSessionSleep`
// for harnesses that call a command hook (Claude Code, Antigravity) instead of loading a pi extension.
// No opinion is empty stdout for both harnesses (agy reads `{}` as deny).
import { appendFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { check, trackSessionSleep } from "./guard.ts";

const LOG = process.env.GUARD_LOG || join(homedir(), ".local", "state", "guard.jsonl");
const SLEEP_STATE = process.env.GUARD_SLEEP_STATE || join(homedir(), ".local", "state", "guard-sleep.json");
const SLEEP = "guard: this waits in the foreground";

function log(entry) {
  try { mkdirSync(dirname(LOG), { recursive: true }); appendFileSync(LOG, JSON.stringify({ ts: new Date().toISOString(), ...entry }) + "\n"); } catch { /* log best effort */ }
}

function loadSleepStore() {
  try {
    const raw = JSON.parse(readFileSync(SLEEP_STATE, "utf8"));
    return raw && typeof raw === "object" ? raw : {};
  } catch {
    return {};
  }
}

function saveSleepStore(store) {
  try {
    mkdirSync(dirname(SLEEP_STATE), { recursive: true });
    writeFileSync(SLEEP_STATE, JSON.stringify(store));
  } catch { /* best effort */ }
}

/** {harness, sessionId, command, cwd, background} for a shell tool call, or undefined otherwise. */
export function readCall(input) {
  if (input?.toolCall) {
    const { name, args = {} } = input.toolCall;
    if (name !== "run_command") return undefined;
    return {
      harness: "agy",
      sessionId: String(input.conversationId ?? "agy-default"),
      command: String(args.CommandLine ?? ""),
      cwd: args.Cwd || input.cwd,
      background: args.Blocking === false,
    };
  }
  if (input?.tool_name !== undefined) {
    if (input.tool_name !== "Bash") return undefined;
    const t = input.tool_input ?? {};
    return {
      harness: "claude",
      sessionId: String(input.session_id ?? "claude-default"),
      command: String(t.command ?? ""),
      cwd: input.cwd,
      background: t.run_in_background === true,
    };
  }
  return undefined;
}

/** The hook's stdout for one stdin object: a deny in that harness's shape, or no opinion. */
export function decide(input, nowMs = Date.now()) {
  const call = readCall(input);
  const none = "";
  if (!call) return none;
  let reason;
  try {
    reason = check(call.command, call.cwd || process.cwd());
    if (!reason && !call.background) {
      const store = loadSleepStore();
      const win = Array.isArray(store[call.sessionId]) ? store[call.sessionId] : [];
      reason = trackSessionSleep(call.command, win, nowMs);
      store[call.sessionId] = win;
      saveSleepStore(store);
    }
  } catch (error) {
    log({ event: "unchecked", harness: call.harness, command: call.command.slice(0, 500), error: String(error).slice(0, 200) });
    return none;
  }
  if (!reason || (call.background && reason.startsWith(SLEEP))) return none;
  log({ harness: call.harness, cwd: call.cwd, command: call.command.slice(0, 500), reason });
  return JSON.stringify(call.harness === "agy"
    ? { decision: "deny", reason }
    : { hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: reason } });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  let input;
  try { input = JSON.parse(readFileSync(0, "utf8")); } catch (error) { log({ event: "unchecked", error: `bad hook input: ${String(error).slice(0, 200)}` }); }
  const out = input === undefined ? "" : decide(input);
  if (out) process.stdout.write(out + "\n");
}
