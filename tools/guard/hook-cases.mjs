// Run: node hook-cases.mjs. Exit 1 on any wrong verdict. Checks hook.mjs maps both harness shapes onto
// guard.ts's verdicts, keeps background waits allowed, and never answers "allow".
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const scratch = mkdtempSync(join(tmpdir(), "hook-cases-"));
process.env.GUARD_LOG = join(scratch, "guard.jsonl"); // before hook.mjs loads: never write the live log
const { decide } = await import("./hook.mjs");

const claude = (command, extra = {}) => ({ hook_event_name: "PreToolUse", tool_name: "Bash", cwd: "/tmp", tool_input: { command, ...extra } });
const agy = (CommandLine, extra = {}) => ({ hookEventName: "PreToolUse", cwd: "/tmp", toolCall: { id: "t1", name: "run_command", args: { CommandLine, Cwd: "/tmp", Blocking: true, ...extra } } });
const deny = (out) => { const o = JSON.parse(out || "{}"); return o.decision === "deny" || o.hookSpecificOutput?.permissionDecision === "deny"; };

const cases = [
  ["deny", claude("sleep 45; tail -3 /tmp/log")],
  ["deny", claude("until curl -sf localhost:8780; do sleep 1; done")],
  ["pass", claude("until curl -sf localhost:8780; do sleep 1; done", { run_in_background: true })],
  ["deny", claude("ssh company-app-vps uptime", { run_in_background: true })], // background exempts only the wait rule
  ["deny", claude("git remote set-url origin git@github.com:x/y.git")],
  ["pass", claude("git status --short")],
  ["pass", { hook_event_name: "PreToolUse", tool_name: "Read", tool_input: { file_path: "/tmp/x" } }],
  ["deny", agy("while ! test -f /tmp/done; do sleep 5; done")],
  ["pass", agy("while ! test -f /tmp/done; do sleep 5; done", { Blocking: false })],
  ["deny", agy("rm -rf /mnt/data/lake/runs/old")],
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
// the script end to end: stdin JSON in, a deny object or nothing out (agy reads `{}` as deny), exit 0
const run = (stdin) => execFileSync(process.execPath, [new URL("./hook.mjs", import.meta.url).pathname], { input: stdin, encoding: "utf8" }).trim();
for (const [want, stdin] of [["deny", JSON.stringify(agy("sleep 60"))], ["pass", JSON.stringify(claude("echo hi"))], ["pass", "not json"]]) {
  const out = run(stdin);
  const got = deny(out) ? "deny" : "pass";
  if (got !== want || (got === "pass" && out !== "")) { bad++; console.log(`FAIL script ${want} ${stdin.slice(0, 60)} -> ${out}`); } else console.log(`ok   script ${want} ${stdin.slice(0, 60)}`);
}
const logged = readFileSync(process.env.GUARD_LOG, "utf8").trim().split("\n").length;
if (logged !== 8) { bad++; console.log(`FAIL expected 8 entries (7 denials, 1 unchecked) in the scratch log, got ${logged}`); }
rmSync(scratch, { recursive: true, force: true });
const total = cases.length + 3;
console.log(`${total - bad}/${total} right`);
process.exit(bad ? 1 : 0);
