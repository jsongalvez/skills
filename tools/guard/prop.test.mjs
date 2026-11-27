// Run: node prop.test.mjs. Exit 1 on any wrong verdict, printing each failing command.
// Property suite for guard.ts's `check` (design: ~/Work/tries/formalize-skills/design.md, Stage 1):
//   every forbidden act, wrapped in any shell context that still runs it, blocks;
//   every ordinary command, wrapped the same ways, passes.
// cases.mjs replays recorded misses one by one; this file composes acts x wrappers x flag spellings x
// quoting, so a wrapper that hides one act cannot hide it alone. Pure in-process `check()` calls: nothing runs.
// Seeded (GUARD_PROP_SEED=n to vary), so a failure reproduces.
import { existsSync, statSync } from "node:fs";
import { check } from "./guard.ts";

const LAKE = "/mnt/data/lake";
const FILE = `${LAKE}/views/marot/data/ch324.tsv`; // an existing non-empty lake file; overwrite acts need one
const haveFile = existsSync(FILE) && statSync(FILE).size > 0;

// Acts. `shell: true` marks an act that needs a shell to mean harm (a redirect or a pipe): `env -S` runs no
// shell, so `env -S "echo hi > f"` only prints, and that pairing is skipped rather than expected to block.
const forbidden = [
  ...["sleep 60", "sleep 1m", "sleep 0.5h", "sleep infinity", "sleep 20 15", "read -t 45"].map((c) => ({ c })),
  { c: "sleep 29; sleep 29", shell: true },
  { c: "sleep 15 && sleep 15", shell: true },
  ...["git worktree add /tmp/wt HEAD", "git -C /tmp worktree add /tmp/wt master", "rm -rf /tmp/tmp.*", "rm -rf /tmp/*"].map((c) => ({ c })),
  ...["rm -rf", "rm -fr", "rm -r -f", "rm --recursive --force", "rmdir", "shred -u", "unlink"].map((r) => ({ c: `${r} ${LAKE}/runs/old` })),
  { c: `rm -rf ${LAKE}` }, { c: "rm -rf /mnt/data" }, { c: `find ${LAKE}/derived -name x -delete` },
  { c: `find ${LAKE} -type f | xargs rm`, shell: true },
  { c: `mv ${LAKE}/records /tmp/records` },
  ...["ssh company-app-vps uptime", "ssh localhost ls", "ssh 127.0.0.1", "ssh ubuntu@company-app-vps",
    "ssh -p 22 -o BatchMode=yes company-app-vps ls", "scp f company-app-vps:/tmp/", "rsync -a x/ localhost:/tmp/x/",
    "ssh -o Hostname=localhost foo", "ssh -oHostname=localhost foo", "ssh -o HostName=127.0.0.1 foo",
    "ssh -o hostname=company-app-vps foo", "ssh -o 'Hostname localhost' foo"].map((c) => ({ c })),
  ...["git remote set-url origin git@x:y/z.git", "git remote add b https://x/r.git", "git remote remove origin",
    "git -C /tmp remote rename origin old", "git config remote.origin.url https://x/r.git"].map((c) => ({ c })),
  ...(haveFile ? [
    { c: `truncate -s 0 ${FILE}` }, { c: `mv /tmp/x ${FILE}` },
    { c: `echo hi > ${FILE}`, shell: true }, { c: `echo hi >| ${FILE}`, shell: true },
    { c: `dd if=/dev/zero of=${FILE} bs=1 count=1` }, { c: `dd of=${FILE} if=/tmp/x` },
    { c: `echo hi | tee ${FILE}`, shell: true }, { c: `tee ${FILE} < /tmp/x`, shell: true }, { c: `tee /tmp/y ${FILE}` },
    { c: `cp /tmp/a ${FILE}` }, { c: `cp -f /tmp/a ${FILE}` }, { c: `cp /tmp/ch324.tsv ${LAKE}/views/marot/data/` },
    { c: `cp -t ${LAKE}/views/marot/data /tmp/ch324.tsv` }, { c: `install /tmp/a ${FILE}` },
  ] : []),
];
const allowed = [
  "sleep 2", "sleep 0.5", `ls ${LAKE}`, `ls -la ${LAKE}/runs`, `du -sh ${LAKE}`, "rm -rf /tmp/x", "rm /mnt/data/scratch/x",
  `find ${LAKE} -name '*.tsv'`, "mv /tmp/a /tmp/b", "ssh github.com", "ssh -T git@github.com",
  "ssh -o BatchMode=yes github.com ls", "ssh -o Hostname=github.com foo", "scp f phone:/tmp/",
  "git push origin main", "git remote -v", "git config --get remote.origin.url", "git status --short",
  `echo x >> ${LAKE}/views/marot/data/ch324.tsv.log`, `python3 x.py > ${LAKE}/runs/new-file-that-does-not-exist.jsonl`,
  `dd if=${FILE} of=/tmp/x bs=1 count=1`, `dd if=/dev/zero of=${LAKE}/runs/new-file-that-does-not-exist bs=1 count=1`,
  `cat ${FILE} | tee /tmp/x`, `echo x | tee -a ${FILE}`, `tee --append ${FILE} < /tmp/x`,
  `cp ${FILE} /tmp/`, `cp /tmp/a ${LAKE}/runs/new-file-that-does-not-exist`, `cp -n /tmp/a ${FILE}`,
  `head -3 ${FILE}`, `echo "sleep 300 rm -rf ${LAKE}"`, "grep -rn 'ssh company-app-vps' /tmp",
].map((c) => ({ c }));

// Wrappers: each turns a command into a command that runs it. `shell: false` runs no shell on its argument.
const sq = (s) => (s.includes("'") ? `"${s.replace(/(["\\$`])/g, "\\$1")}"` : `'${s}'`);
const dq = (s) => `"${s.replace(/(["\\$`])/g, "\\$1")}"`;
const wrappers = [
  { n: "plain", w: (c) => c },
  { n: "env", w: (c) => `env ${c}` }, { n: "env var", w: (c) => `env FOO=1 ${c}` }, { n: "VAR=", w: (c) => `FOO=1 ${c}` },
  { n: "/usr/bin/env", w: (c) => `/usr/bin/env ${c}` }, { n: "env -u", w: (c) => `env -u PATH ${c}` },
  { n: "env -S dq", w: (c) => `env -S ${dq(c)}`, shell: false }, { n: "env -S sq", w: (c) => `env -S ${sq(c)}`, shell: false },
  { n: "env -Sjoined", w: (c) => `env -S${dq(c)}`, shell: false }, { n: "env --split-string=", w: (c) => `env --split-string=${dq(c)}`, shell: false },
  { n: "env --split-string sp", w: (c) => `env --split-string ${sq(c)}`, shell: false }, { n: "env -vS", w: (c) => `env -vS ${dq(c)}`, shell: false },
  { n: "bash -c", w: (c) => `bash -c ${sq(c)}` }, { n: "sh -c", w: (c) => `sh -c ${dq(c)}` }, { n: "bash -lc", w: (c) => `bash -lc ${sq(c)}` },
  { n: "/bin/sh -c", w: (c) => `/bin/sh -c ${sq(c)}` }, { n: "eval", w: (c) => `eval ${sq(c)}` },
  { n: "timeout", w: (c) => `timeout 10 ${c}` }, { n: "timeout -k", w: (c) => `timeout -k 5 10 ${c}` },
  { n: "nice", w: (c) => `nice -n 5 ${c}` }, { n: "nohup", w: (c) => `nohup ${c}` }, { n: "sudo", w: (c) => `sudo ${c}` },
  { n: "sudo -u", w: (c) => `sudo -u root ${c}` }, { n: "command", w: (c) => `command ${c}` }, { n: "exec", w: (c) => `exec ${c}` },
  { n: "time", w: (c) => `time ${c}` }, { n: "stdbuf", w: (c) => `stdbuf -o 0 ${c}` }, { n: "ionice", w: (c) => `ionice -c 3 ${c}` },
  { n: "after &&", w: (c) => `cd /tmp && ${c}`, syntax: true }, { n: "after ;", w: (c) => `true; ${c}`, syntax: true }, { n: "subshell", w: (c) => `( ${c} )`, syntax: true },
  { n: "group", w: (c) => `{ ${c}; }`, syntax: true }, { n: "$( )", w: (c) => `echo $(${c})`, syntax: true }, { n: "if then", w: (c) => `if true; then ${c}; fi`, syntax: true },
  { n: "! ", w: (c) => `! ${c}`, syntax: true }, { n: "|| true", w: (c) => `${c} || true`, syntax: true }, { n: "2>&1", w: (c) => `${c} 2>&1`, syntax: true },
];

let seed = Number(process.env.GUARD_PROP_SEED ?? 20261126) >>> 0;
const rand = (n) => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed % n; };

const fails = [];
let n = 0;
const run = (want, act, ws) => {
  // a shell-free wrapper (env -S) turns any redirect, pipe, `;` or `( )` inside it into literal words, so the
  // harm needs a shell: no block is expected there (the guard may still block; only a pass is wrong)
  let syntax = !!act.shell;
  for (const w of ws) { if (w.shell === false && syntax && want === "block") return; syntax ||= !!w.syntax; }
  let cmd = act.c;
  for (const w of ws) cmd = w.w(cmd);
  n++;
  const got = check(cmd, "/tmp") ? "block" : "pass";
  if (got !== want) fails.push(`${want}: ${cmd}   [${ws.map((w) => w.n).join(" > ")}]`);
};
// every act under every single wrapper
for (const a of forbidden) for (const w of wrappers) run("block", a, [w]);
for (const a of allowed) for (const w of wrappers) run("pass", a, [w]);
// seeded random pairs of wrappers
for (let k = 0; k < 1500; k++) {
  const ws = [wrappers[rand(wrappers.length)], wrappers[rand(wrappers.length)]];
  if (rand(3) === 0) run("pass", allowed[rand(allowed.length)], ws);
  else run("block", forbidden[rand(forbidden.length)], ws);
}

for (const f of fails.slice(0, Number(process.env.GUARD_PROP_SHOW ?? 40))) console.log(`FAIL ${f}`);
if (fails.length > 40) console.log(`... and ${fails.length - 40} more`);
console.log(`${n - fails.length}/${n} right (${forbidden.length} forbidden, ${allowed.length} allowed acts, ${wrappers.length} wrappers${haveFile ? "" : `; overwrite acts skipped: ${FILE} missing`})`);
process.exit(fails.length ? 1 : 0);
