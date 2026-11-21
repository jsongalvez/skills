// Run: node cases.mjs (Node >= 23 strips the types in guard.ts). Exit 1 on any wrong verdict.
// "block" rows are recorded misses (replayed verbatim) or faithful forms of a banned act;
// "pass" rows are ordinary commands the guard must let through.
import { check } from "./guard.ts";

const H = "/home/ubuntu";
const cases = [
  // recorded miss: foreground polling (sessions, 2026-11; layer-principle inventory "70s polling")
  ["block", `sleep 45; ibx "pgrep -f setup-worker.sh >/dev/null && echo running; tail -3 /data/workspace/setup.log"`],
  ["block", `sleep 150; ibx "pgrep -f setup-worker.sh >/dev/null && echo running; tail -2 /data/workspace/setup.log"`],
  ["block", `until curl -sf localhost:8780; do sleep 1; done`],
  ["block", `while ! test -f /tmp/done; do sleep 5; done; cat /tmp/done`],
  ["block", `timeout 600 bash -c 'while pgrep x; do sleep 2; done'`],
  ["block", `sleep 1m`],
  ["block", `sleep infinity`],
  ["block", `sleep 20 10`],
  // ssh to this machine
  ["block", `ssh company-app-vps uptime`],
  ["block", `ssh -p 22 -o BatchMode=yes ubuntu@company-app-vps 'ls'`],
  ["block", `scp file ubuntu@company-app-vps:/tmp/`],
  ["block", `rsync -a x/ company-app-vps:/tmp/x/`],
  ["block", `ssh localhost ls`],
  ["block", `ssh 127.0.0.1`],
  ["block", `cd /tmp && sudo ssh company-app-vps`],
  // lake data
  ["block", `rm -rf /mnt/data/lake/runs/old`],
  ["block", `cd /mnt/data/lake && rm -r raw`],
  ["block", `rm -rf /mnt/data`],
  ["block", `find /mnt/data/lake/derived -name '*.tmp' -delete`],
  ["block", `find /mnt/data/lake -type f | xargs rm`],
  ["block", `mv /mnt/data/lake/records /tmp/records`],
  ["block", `mv /tmp/x.tsv /mnt/data/lake/views/marot/data/ch324.tsv`],
  ["block", `echo hi > /mnt/data/lake/views/marot/data/ch324.tsv`],
  ["block", `truncate -s 0 /mnt/data/lake/views/marot/data/ch324.tsv`],
  ["block", `bash -c "rm -f /mnt/data/lake/inbox/*"`],
  // remotes
  ["block", `git remote set-url origin git@github.com:x/y.git`],
  ["block", `git -C ~/Work/literary-mt remote add backup https://example.com/r.git`],
  ["block", `git remote rename origin old`],
  ["block", `git remote remove origin`],
  ["block", `git config remote.origin.url https://example.com/r.git`],
  // ordinary work
  ["pass", `systemctl --user restart litmt-site.service; sleep 2; curl -s -o /dev/null -w '%{http_code}' localhost:8780`],
  ["pass", `kill 3739454; sleep 2; ps -p 3739376 >/dev/null && echo still || echo gone`],
  ["pass", `for i in 1 2 3; do curl -sf x && break; sleep 2; done`],
  ["pass", `rm /tmp/x; rm -rf /mnt/data/scratch/lead/tmp`],
  ["pass", `git push origin main && git remote -v && git config --get remote.origin.url`],
  ["pass", `ls /mnt/data/lake/runs; cat /mnt/data/lake/views/marot/data/ch324.tsv | head`],
  ["pass", `python3 x.py > /mnt/data/lake/runs/new-file-that-does-not-exist.jsonl`],
  ["pass", `echo x >> /mnt/data/lake/views/marot/data/ch324.tsv.log 2>&1`],
  ["pass", `cp /mnt/data/lake/views/marot/data/ch324.tsv /tmp/`],
  ["pass", `grep -rn "ssh company-app-vps" ~/.pi/agent/AGENTS.md`],
  ["pass", `ssh github.com; ssh -T git@github.com`],
  ["pass", `echo "sleep 300 is bad"; git log --oneline -3`],
  ["pass", `mv /tmp/a /tmp/b; cd ${H}/Work && rm -f junk.txt`],
];

let bad = 0;
for (const [want, cmd] of cases) {
  const reason = check(cmd, "/home/ubuntu/Work/skills");
  const got = reason ? "block" : "pass";
  if (got !== want) bad++;
  console.log(`${got === want ? "ok  " : "FAIL"} ${want.padEnd(5)} ${cmd.slice(0, 90)}${reason && got !== want ? `\n      ${reason}` : ""}`);
}
console.log(`${cases.length - bad}/${cases.length} right`);
process.exit(bad ? 1 : 0);
