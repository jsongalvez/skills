#!/usr/bin/env node
// PreToolUse adapter: runs guard.ts's `check` for harnesses that call a command hook instead of
// loading a pi extension. One script, two stdin shapes (field names checked 2026-11-26):
//   Claude Code  {hook_event_name:"PreToolUse", tool_name:"Bash", tool_input:{command, run_in_background}, cwd}
//                deny = {"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny",...}}
//   Antigravity  {hookEventName:"PreToolUse", toolCall:{name:"run_command", args:{CommandLine, Cwd, Blocking}}, cwd}
//                deny = {"decision":"deny","reason":...}
// No opinion is empty stdout for both. Probed live on agy 1.5.17: empty stdout lets the command run, but
// `{}` DENIES it (empty decision), and "allow" would auto-approve past plan mode, so neither is ever sent.
// A background run (Claude run_in_background, agy Blocking:false) may wait: the sleep rule is skipped there.
// Fails open, like guard.ts: unreadable input or a parser bug prints no opinion and is logged as unchecked.
// Tests: node hook-cases.mjs. Wiring: tools/guard/read-only-profiles.md, "Hooks".
import { appendFileSync, mkdirSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { check } from "./guard.ts";

const LOG = process.env.GUARD_LOG || join(homedir(), ".local", "state", "guard.jsonl"); // tests point it at scratch
const SLEEP = "guard: this waits in the foreground";

function log(entry) {
  try { mkdirSync(dirname(LOG), { recursive: true }); appendFileSync(LOG, JSON.stringify({ ts: new Date().toISOString(), ...entry }) + "\n"); } catch { /* the verdict stands without the log */ }
}

/** {harness, command, cwd, background} for a shell tool call, or undefined for any other call. */
export function readCall(input) {
  if (input?.toolCall) {
    const { name, args = {} } = input.toolCall;
    if (name !== "run_command") return undefined;
    return { harness: "agy", command: String(args.CommandLine ?? ""), cwd: args.Cwd || input.cwd, background: args.Blocking === false };
  }
  if (input?.tool_name !== undefined) {
    if (input.tool_name !== "Bash") return undefined;
    const t = input.tool_input ?? {};
    return { harness: "claude", command: String(t.command ?? ""), cwd: input.cwd, background: t.run_in_background === true };
  }
  return undefined;
}

/** The hook's stdout for one stdin object: a deny in that harness's shape, or no opinion. */
export function decide(input) {
  const call = readCall(input);
  const none = "";
  if (!call) return none;
  let reason;
  try {
    reason = check(call.command, call.cwd || process.cwd());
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
