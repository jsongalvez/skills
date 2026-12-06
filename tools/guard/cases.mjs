// Run: node cases.mjs (Node >= 23 strips the types in guard.ts). Exit 1 on any wrong verdict.
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const scratch = mkdtempSync(join(tmpdir(), "guard-cases-"));
const LAKE = join(scratch, "protected", "lake");
const FILE = join(LAKE, "views", "data", "sample.tsv");
mkdirSync(join(LAKE, "views", "data"), { recursive: true });
writeFileSync(FILE, "col1\tcol2\n1\t2\n");
process.env.GUARD_PROTECTED_PATHS = LAKE;
process.env.GUARD_SELF_HOSTS = "test-self-vps";
process.env.SKILLS_POLICY_CONFIG = join(scratch, "absent-policy.json");

const { check, checkSpawn, trackSessionSleep } = await import("./guard.ts");

const H = "/home/tester";
const cases = [
  ["block", `sleep 45; tail -3 /tmp/setup.log`],
  ["block", `sleep 150; echo done`],
  ["block", `until curl -sf localhost:8780; do sleep 1; done`],
  ["block", `while ! test -f /tmp/done; do sleep 5; done; cat /tmp/done`],
  ["block", `timeout 600 bash -c 'while pgrep x; do sleep 2; done'`],
  ["block", `sleep 1m`],
  ["block", `sleep infinity`],
  ["block", `sleep 20 10`],
  ["block", `sleep 29; sleep 29 & wait`],
  ["block", `sleep 28; sleep 28`],
  ["block", `sleep 15 && echo ok && sleep 15`],
  ["block", `read -t 45`],
  ["block", `python3 -c 'import time; time.sleep(60)'`],
  ["block", `node -e 'setTimeout(() => {}, 45000)'`],
  ["block", `git worktree add -q --detach /tmp/wt HEAD`],
  ["block", `git -C /tmp/repo worktree add /tmp/wt master`],
  ["block", `rm -rf /tmp/tmp.*`],
  ["block", `rm -rf /tmp/*`],
  ["block", `cd /tmp && rm -rf tmp.*`],
  // ssh to this machine
  ["block", `ssh test-self-vps uptime`],
  ["block", `ssh -p 22 -o BatchMode=yes user@test-self-vps 'ls'`],
  ["block", `scp file user@test-self-vps:/tmp/`],
  ["block", `rsync -a x/ test-self-vps:/tmp/x/`],
  ["block", `ssh localhost ls`],
  ["block", `ssh 127.0.0.1`],
  ["block", `cd /tmp && sudo ssh test-self-vps`],
  // configured protected path
  ["block", `rm -rf ${LAKE}/runs/old`],
  ["block", `cd ${LAKE} && rm -r raw`],
  ["block", `rm -rf ${join(scratch, "protected")}`],
  ["block", `find ${LAKE}/derived -name '*.tmp' -delete`],
  ["block", `find ${LAKE} -type f | xargs rm`],
  ["block", `mv ${LAKE}/records /tmp/records`],
  ["block", `mv /tmp/x.tsv ${FILE}`],
  ["block", `echo hi > ${FILE}`],
  ["block", `truncate -s 0 ${FILE}`],
  ["block", `bash -c "rm -f ${LAKE}/inbox/*"`],
  ["block", `/usr/bin/env rm -rf ${LAKE}/runs/old`],
  ["block", `/usr/bin/sudo -u root rm -rf ${LAKE}/runs/old`],
  ["block", `env -u PATH -C ${LAKE} rm -f raw`],
  ["block", `env -C${LAKE} bash -c "rm -f raw"`],
  ["block", `cd -P -- ${LAKE} && rm -f raw`],
  ["block", `pushd ${LAKE} && rm -f raw`],
  ["block", `/usr/bin/timeout -k 5 10 sleep 60`],
  ["block", `nice -n 10 stdbuf -o 0 sleep 60`],
  ["block", `env -S "sleep 60"`],
  ["block", `env --split-string="rm -rf ${LAKE}/runs/old"`],
  ["block", `ssh -o Hostname=localhost foo`],
  ["block", `ssh -oHostName=127.0.0.1 foo`],
  ["block", `dd if=/dev/zero of=${FILE} bs=1 count=1`],
  ["block", `echo x | tee ${FILE}`],
  ["block", `cp /tmp/x.tsv ${FILE}`],
  // remotes
  ["block", `git remote set-url origin git@github.com:x/y.git`],
  ["block", `git -C ~/Work/demo remote add backup https://example.com/r.git`],
  ["block", `git remote rename origin old`],
  ["block", `git remote remove origin`],
  ["block", `git config remote.origin.url https://example.com/r.git`],
  // ordinary work
  ["pass", `systemctl --user restart demo.service; sleep 2; curl -s -o /dev/null -w '%{http_code}' localhost:8780`],
  ["pass", `kill 3739454; sleep 2; ps -p 3739376 >/dev/null && echo still || echo gone`],
  ["pass", `for i in 1 2 3; do curl -sf x && break; sleep 2; done`],
  ["pass", `rm /tmp/x; rm -rf /tmp/scratch/lead/tmp`],
  ["pass", `git push origin main && git remote -v && git config --get remote.origin.url`],
  ["pass", `ls ${LAKE}/runs; cat ${FILE} | head`],
  ["pass", `python3 x.py > ${LAKE}/runs/new-file-that-does-not-exist.jsonl`],
  ["pass", `echo x >> ${FILE}.log 2>&1`],
  ["pass", `cp ${FILE} /tmp/`],
  ["pass", `echo x | tee -a ${FILE}; env -S "ls -la"`],
  ["pass", `grep -rn "ssh test-self-vps" ~/.pi/agent/AGENTS.md`],
  ["pass", `ssh github.com; ssh -T git@github.com`],
  ["pass", `echo "sleep 300 is bad"; git log --oneline -3`],
  ["pass", `mv /tmp/a /tmp/b; cd ${H}/Work && rm -f junk.txt`],
  ["pass", `nice -n 10 env -u FOO ls ${LAKE}; cd -P -- /tmp && rm -f junk.txt`],
  ["pass", `git worktree list; git worktree remove --force /tmp/old-wt`],
  ["pass", `rm -rf /tmp/cand-formulate /tmp/verify-at-abc123; python3 -c 'import time; time.sleep(1)'`],
];

const spawnCases = [
  ["block", "Follow BRIEF.md in this directory exactly."],
  ["block", "If ChatGPT limit hits, stop and report."],
  ["block", "$0: no model calls, no paid compute, no web."],
  ["block", "Do not edit pathfinder (at its 1,500-word cap). Report <150 words."],
  ["pass", "Cap: 60 tool calls or 90 min; if no defensible answer, say so and stop."],
  ["pass", "--cap-usd 0, --cap-hours 12, --cap-go 100"],
  ["pass", "stop cleanly at Claude weekly 90% (80% now)."],
  ["pass", "Independent shape check, $0, <=8 calls, no web needed."],
  ["pass", "Budget: at most 60 web calls and 90 minutes."],
  ["pass", "Kill rule (pre-set): misses k03, <10/12 seeded, or >1/12 controls flagged."],
  ["pass", "If a chapter doesn't match, say so and stop."],
  ["pass", "Which file defines REASON in tools/guard? Cap: none (lookup)."],
];

let bad = 0;
for (const [want, task] of spawnCases) {
  const reason = checkSpawn({ tasks: [{ title: "t", task }] });
  const got = reason ? "block" : "pass";
  if (got !== want) bad++;
  console.log(`${got === want ? "ok  " : "FAIL"} ${want.padEnd(5)} spawn: ${task.slice(0, 82).replace(/\s+/g, " ")}`);
}
const multi = checkSpawn({ tasks: [{ title: "ok", task: "Cap: 20 calls." }, { title: "bare", task: "Research X." }] }) ?? "";
if (!multi.includes('"bare"') || multi.includes('"ok"')) { bad++; console.log(`FAIL multi-task spawn: ${multi}`); } else console.log("ok   block spawn: multi-task, names only the bare one");

for (const [want, cmd] of cases) {
  const reason = check(cmd, scratch);
  const got = reason ? "block" : "pass";
  if (got !== want) bad++;
  console.log(`${got === want ? "ok  " : "FAIL"} ${want.padEnd(5)} ${cmd.slice(0, 90)}${reason && got !== want ? `\n      ${reason}` : ""}`);
}
const win = [];
if (trackSessionSleep("sleep 2", win, 1000)) { bad++; console.log("FAIL session sleep 2 blocked"); }
else if (trackSessionSleep("sleep 25", win, 2000)) { bad++; console.log("FAIL session first sleep 25 blocked"); }
else if (!trackSessionSleep("sleep 25", win, 3000)) { bad++; console.log("FAIL session second sleep 25 passed"); }
else if (trackSessionSleep("sleep 20", win, 130_000)) { bad++; console.log("FAIL session sleep after window expiry blocked"); }
else console.log("ok   session sliding-window sleep burst guard");

rmSync(scratch, { recursive: true, force: true });
const total = cases.length + spawnCases.length + 2;
console.log(`${total - bad}/${total} right`);
process.exit(bad ? 1 : 0);
