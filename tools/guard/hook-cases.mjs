// Run: node hook-cases.mjs. Exit 1 on any wrong verdict. Checks hook.mjs maps both harness shapes onto
// guard.ts's verdicts, enforces cross-harness sliding sleep windows, keeps background waits allowed, and never answers "allow".
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const scratch = mkdtempSync(join(tmpdir(), "hook-cases-"));
const LAKE = join(scratch, "protected-lake");
mkdirSync(LAKE, { recursive: true });
process.env.GUARD_LOG = join(scratch, "guard.jsonl");
process.env.GUARD_SLEEP_STATE = join(scratch, "sleep.json");
process.env.GUARD_PROTECTED_PATHS = LAKE;
process.env.GUARD_SELF_HOSTS = "test-self-vps";
process.env.SKILLS_POLICY_CONFIG = join(scratch, "absent-policy.json");

const { decide } = await import("./hook.mjs");

const claude = (command, extra = {}, sid = "c-main") => ({
  hook_event_name: "PreToolUse",
  session_id: sid,
  tool_name: "Bash",
  cwd: "/tmp",
  tool_input: { command, ...extra },
});
const agy = (CommandLine, extra = {}, cid = "a-main") => ({
  hookEventName: "PreToolUse",
  conversationId: cid,
  cwd: "/tmp",
  toolCall: { id: "t1", name: "run_command", args: { CommandLine, Cwd: "/tmp", Blocking: true, ...extra } },
});
const deny = (out) => { const o = JSON.parse(out || "{}"); return o.decision === "deny" || o.hookSpecificOutput?.permissionDecision === "deny"; };

const cases = [
  ["deny", claude("sleep 45; tail -3 /tmp/log")],
  ["deny", claude("until curl -sf localhost:8780; do sleep 1; done")],
  ["pass", claude("until curl -sf localhost:8780; do sleep 1; done", { run_in_background: true })],
  ["deny", claude("ssh test-self-vps uptime", { run_in_background: true })],
  ["deny", claude("git remote set-url origin git@github.com:x/y.git")],
  ["pass", claude("git status --short")],
  ["pass", { hook_event_name: "PreToolUse", tool_name: "Read", tool_input: { file_path: "/tmp/x" } }],
  ["deny", agy("while ! test -f /tmp/done; do sleep 5; done")],
  ["pass", agy("while ! test -f /tmp/done; do sleep 5; done", { Blocking: false })],
  ["deny", agy(`rm -rf ${LAKE}/runs/old`)],
  ["pass", agy("ls -la")],
  ["pass", { hookEventName: "PreToolUse", toolCall: { name: "view_file", args: { AbsolutePath: "/tmp/x" } } }],
  ["pass", {}],
];
let bad = 0;
for (const [want, input] of cases) {
  const out = decide(input);
  const got = deny(out) ? "deny" : "pass";
  const ok = got === want && (got === "deny" || out === "") && !out.includes('"allow"');
  if (!ok) bad++;
  console.log(`${ok ? "ok  " : "FAIL"} ${want.padEnd(4)} ${JSON.stringify(input).slice(0, 100)}${ok ? "" : `\n      ${out}`}`);
}

// Cross-harness sliding sleep burst window (Claude & Agy)
const c1 = decide(claude("sleep 20", {}, "burst-claude"), 1000);
const c2 = decide(claude("sleep 15", {}, "burst-claude"), 5000);
if (c1 !== "" || !deny(c2)) { bad++; console.log(`FAIL claude sliding sleep burst: c1=${c1} c2=${c2}`); }
else console.log("ok   claude sliding sleep burst blocked");

const a1 = decide(agy("sleep 20", {}, "burst-agy"), 1000);
const a2 = decide(agy("sleep 15", {}, "burst-agy"), 5000);
if (a1 !== "" || !deny(a2)) { bad++; console.log(`FAIL agy sliding sleep burst: a1=${a1} a2=${a2}`); }
else console.log("ok   agy sliding sleep burst blocked");

const run = (stdin) => execFileSync(process.execPath, [new URL("./hook.mjs", import.meta.url).pathname], { input: stdin, encoding: "utf8" }).trim();
for (const [want, stdin] of [["deny", JSON.stringify(agy("sleep 60"))], ["pass", JSON.stringify(claude("echo hi"))], ["pass", "not json"]]) {
  const out = run(stdin);
  const got = deny(out) ? "deny" : "pass";
  if (got !== want || (got === "pass" && out !== "")) { bad++; console.log(`FAIL script ${want} ${stdin.slice(0, 60)} -> ${out}`); } else console.log(`ok   script ${want} ${stdin.slice(0, 60)}`);
}
const logged = readFileSync(process.env.GUARD_LOG, "utf8").trim().split("\n").length;
if (logged !== 10) { bad++; console.log(`FAIL expected 10 entries in scratch log, got ${logged}`); }
rmSync(scratch, { recursive: true, force: true });
const total = cases.length + 5;
console.log(`${total - bad}/${total} right`);
process.exit(bad ? 1 : 0);
