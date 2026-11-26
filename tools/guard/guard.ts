/**
 * guard: refuse bash commands whose error the machine can see in the command text.
 *
 * Owner 2026-11-21 approved the inventory in ~/Work/tries/layer-principle/pathfinder.md
 * ("you can go with all and the cheap fixes with no recorded failure"). Each rule below was
 * text the agent had to remember; here the command itself is the sensor, and the call is
 * refused before it runs (strongest-layer: a block on a sensed condition).
 *
 *  1. ssh/scp/sftp/rsync/mosh to this machine (company-app-vps, localhost, any own address):
 *     the agent runs on it. (machine AGENTS.md)
 *  2. `sleep` of 30s or more, or any `sleep` inside a while/until loop: polling. Recorded
 *     miss: 70s polling, session 11648. (OptChat: never poll; use the background tool.)
 *  3. rm/rmdir/unlink/shred/truncate, `find -delete`, `xargs rm`, mv out of or over a file,
 *     or a `>` redirect, `dd of=`, `tee` (not -a) or `cp`/`install` onto an existing non-empty file, for a path in /mnt/data/lake or an
 *     ancestor of it: the owner's data. (litmt AGENTS: ask before deleting data.)
 *  4. `git remote add|set-url|remove|rm|rename` and `git config remote.*.url`: changing a
 *     remote is the owner's call. (principles: asking the user)
 *  5. A `spawn` task whose text names no stop on spend (a cap on calls, tokens, rounds, time or
 *     quota %, or "stop if/when ...") and no exit for "no answer". Recorded misses: retro
 *     2026-11-18 C1 (variant series, ~80M tok) and C3 (washer research, ~29M tok); triage left
 *     both as "Practice: ..." (~/Work/tries/decompose-own/proposals.md B1). `$0` and "don't spend
 *     money" alone do not count: they bar cash, not quota. A lookup says `Cap: none (lookup)`.
 *
 * Rules 1-4 inspect the `bash` tool, rule 5 the `spawn` tool; the background tool is the way out for rule 2.
 * What it cannot see: a path or host hidden in a variable, a script file that does the act,
 * a python/node one-liner; appends (`>>`, `tee -a`, `dd oflag=append`) pass on purpose; a stop written only in a file the brief points to (put it in the task);
 * stop words that describe rather than set a stop ("every brief needs a cap" passes). Cases and their expected verdicts: cases.mjs (run `node cases.mjs`); wrapper x act properties: prop.test.mjs.
 * Install: list this file under `extensions` in ~/.pi/agent/settings.json, then /reload.
 * Every refusal is logged to ~/.local/state/guard.jsonl.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { appendFileSync, mkdirSync, realpathSync, statSync } from "node:fs";
import { homedir, hostname, networkInterfaces } from "node:os";
import { dirname, isAbsolute, join, normalize, resolve } from "node:path";

const LAKE = "/mnt/data/lake";
const LOG = join(homedir(), ".local", "state", "guard.jsonl");

function selfHosts(): Set<string> {
  const hosts = new Set(["company-app-vps", "localhost", "::1", "0.0.0.0", hostname().toLowerCase()]);
  try {
    for (const list of Object.values(networkInterfaces())) for (const a of list ?? []) hosts.add(a.address.toLowerCase());
  } catch { /* the names above still hold */ }
  return hosts;
}
const SELF = selfHosts();

type Cmd = { words: string[]; redirects: { op: string; target: string }[] };

/** Split a command line into simple commands, honouring quotes. Separators: ; & | newline ( ) ` $( { }. */
export function parse(src: string): Cmd[] {
  const cmds: Cmd[] = [];
  let cur: Cmd = { words: [], redirects: [] };
  let word = "";
  let has = false;
  let pendingRedirect = "";
  const endWord = () => {
    if (!has) return;
    if (pendingRedirect) { cur.redirects.push({ op: pendingRedirect, target: word }); pendingRedirect = ""; }
    else cur.words.push(word);
    word = ""; has = false;
  };
  const endCmd = () => { endWord(); if (cur.words.length || cur.redirects.length) cmds.push(cur); cur = { words: [], redirects: [] }; };
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (c === "\\" && i + 1 < src.length) { word += src[++i]; has = true; continue; }
    if (c === "'") { const j = src.indexOf("'", i + 1); const end = j < 0 ? src.length : j; word += src.slice(i + 1, end); has = true; i = end; continue; }
    if (c === '"') {
      let j = i + 1; let s = "";
      while (j < src.length && src[j] !== '"') { if (src[j] === "\\" && j + 1 < src.length) j++; s += src[j]; j++; }
      word += s; has = true; i = j; continue;
    }
    if (c === "#" && !has) { const j = src.indexOf("\n", i); i = j < 0 ? src.length : j - 1; continue; }
    if (c === " " || c === "\t") { endWord(); continue; }
    if (c === "$" && src[i + 1] === "(") { endCmd(); i++; continue; }
    if (";&|\n()`{}".includes(c)) { if ((c === "{" || c === "}") && has) { word += c; continue; } endCmd(); continue; }
    if (c === ">" || (c === "<" && src[i + 1] !== "(")) {
      const fd = has && /^\d+$/.test(word) ? word : "";
      if (fd) { word = ""; has = false; } else endWord();
      let op = c;
      while (src[i + 1] === ">" || src[i + 1] === "&" || src[i + 1] === "|") op += src[++i];
      if (op.includes("&")) { // >&2, &> are fd moves or both-stream writes
        if (op === ">&" && /\d|-/.test(src[i + 1] ?? "")) { i++; continue; }
      }
      pendingRedirect = fd + op;
      continue;
    }
    word += c; has = true;
  }
  endCmd();
  return cmds;
}

const WRAPPERS = new Set(["sudo", "env", "nohup", "nice", "time", "command", "exec", "builtin", "stdbuf", "ionice", "doas"]);
const WRAPPER_ARG_FLAGS: Record<string, Set<string>> = {
  sudo: new Set(["-u", "-g", "-C", "-h", "-p", "-r", "-t", "-T", "-U"]),
  env: new Set(["-u", "--unset", "-C", "--chdir"]),
  nice: new Set(["-n", "--adjustment"]),
  stdbuf: new Set(["-i", "--input", "-o", "--output", "-e", "--error"]),
  ionice: new Set(["-c", "--class", "-n", "--classdata", "-p", "-P", "-u"]),
  doas: new Set(["-u", "-C"]),
  timeout: new Set(["-k", "--kill-after", "-s", "--signal"]),
};
/** The words of the command proper (and any env -C/--chdir dir override): drop leading VAR=x, wrappers (even absolute paths) and their flags, `timeout N`. */
function unwrap(words: string[]): { words: string[]; chdir?: string } {
  let w = [...words];
  let chdir: string | undefined;
  for (;;) {
    if (w.length && /^[A-Za-z_][A-Za-z0-9_]*=/.test(w[0])) { w.shift(); continue; }
    const name = base(w[0] ?? "");
    if (w.length && (WRAPPERS.has(name) || name === "timeout")) {
      w.shift();
      const takesArg = WRAPPER_ARG_FLAGS[name];
      while (w.length && w[0].startsWith("-")) {
        const flag = w.shift()!;
        if (flag === "--") break;
        if (name === "env" && flag.startsWith("--chdir=")) { chdir = flag.slice("--chdir=".length); continue; }
        if (name === "env" && flag.startsWith("-C") && flag.length > 2) { chdir = flag.slice(2); continue; }
        if (name === "env" && (flag === "-C" || flag === "--chdir") && w.length) { chdir = w.shift(); continue; }
        // env -S STRING / -SSTRING / -vS STRING / --split-string[=]STRING: STRING is split into the command's words
        const split = name === "env" ? (/^--split-string(?:=([\s\S]*))?$/.exec(flag) ?? /^-[iv0]*S([\s\S]*)$/.exec(flag)) : null;
        if (split) {
          const text = split[1] || (w.length ? w.shift()! : "");
          w = [...(parse(text)[0]?.words ?? []), ...w];
          break;
        }
        if (takesArg?.has(flag) && w.length) w.shift();
      }
      if (name === "timeout" && w.length) w.shift(); // duration positional arg
      continue;
    }
    if (w.length && (w[0] === "do" || w[0] === "then" || w[0] === "else" || w[0] === "!")) { w.shift(); continue; }
    return { words: w, chdir };
  }
}
const core = (words: string[]) => unwrap(words).words;
const base = (w: string) => w.split("/").pop() ?? w;

/** Scripts run by bash -c / sh -c / eval / ssh are checked as commands too. */
function inner(words: string[]): string[] {
  const c = core(words);
  const name = base(c[0] ?? "");
  if (["bash", "sh", "zsh", "dash"].includes(name)) {
    const i = c.findIndex((x, k) => k > 0 && /^-[a-z]*c[a-z]*$/.test(x));
    return i > 0 && c[i + 1] ? [c[i + 1]] : [];
  }
  if (name === "eval") return [c.slice(1).join(" ")];
  if (name === "watch") return [c.slice(1).filter((x) => !x.startsWith("-")).join(" ")];
  return [];
}

// 1. ssh to this machine
const REMOTE = new Set(["ssh", "scp", "sftp", "rsync", "mosh", "autossh", "sshfs"]);
function hostOf(arg: string): string {
  let h = arg.replace(/^[a-z]+:\/\//, "");
  h = h.includes("@") ? h.slice(h.lastIndexOf("@") + 1) : h;
  if (h.startsWith("[")) return h.slice(1, h.indexOf("]")).toLowerCase();
  return h.split(/[:/]/)[0].toLowerCase();
}
function sshToSelf(c: string[]): boolean {
  if (!REMOTE.has(base(c[0] ?? ""))) return false;
  const name = base(c[0]);
  const args = c.slice(1);
  for (let k = 0; k < args.length; k++) {
    const a = args[k];
    // -o Hostname=X / -oHostname=X / -o "Hostname X" names the host the connection really goes to
    const opt = a === "-o" ? args[++k] ?? "" : a.startsWith("-o") ? a.slice(2) : undefined;
    if (opt !== undefined) {
      const m = /^\s*hostname\s*[=\s]\s*(\S+)/i.exec(opt);
      if (m && (SELF.has(hostOf(m[1])) || hostOf(m[1]).startsWith("127."))) return true;
      continue;
    }
    if (a.startsWith("-")) continue;
    const h = hostOf(a);
    if (SELF.has(h) || h.startsWith("127.")) {
      if (name === "ssh" || name === "mosh" || name === "autossh" || a.includes(":") || a.includes("@")) return true;
    }
  }
  return false;
}

// 2. sleep
function seconds(arg: string): number {
  if (arg === "infinity" || arg === "inf") return Infinity;
  const m = /^(\d*\.?\d+)([smhd]?)$/.exec(arg);
  if (!m) return 0;
  return Number(m[1]) * ({ "": 1, s: 1, m: 60, h: 3600, d: 86400 } as Record<string, number>)[m[2]];
}
const sleepTotal = (c: string[]) => (base(c[0] ?? "") === "sleep" ? c.slice(1).reduce((s, a) => s + seconds(a), 0) : -1);

// 3. the lake
function lakePath(arg: string, cwd: string): string | undefined {
  if (!arg || arg.startsWith("-")) return undefined;
  const expanded = arg.replace(/^~(?=$|\/)/, homedir());
  if (/[$`]/.test(expanded) && !expanded.includes(LAKE)) return undefined;
  let p = normalize(isAbsolute(expanded) ? expanded : resolve(cwd, expanded)).replace(/\/+$/, "") || "/";
  p = p.replace(/\*.*$/, "").replace(/\/+$/, "") || "/"; // a glob reaches everything under its stem
  try { p = realpathSync(p); } catch { try { p = join(realpathSync(dirname(p)), p.split("/").pop()!); } catch { /* keep as is */ } }
  if (p === LAKE || p.startsWith(LAKE + "/")) return p;
  if (LAKE.startsWith(p === "/" ? "/" : p + "/")) return p; // an ancestor holds the lake
  return undefined;
}
function nonEmptyFile(p: string): boolean {
  try { const s = statSync(p); return s.isFile() && s.size > 0; } catch { return false; }
}
const DELETERS = new Set(["rm", "rmdir", "unlink", "shred", "truncate", "srm"]);
function lakeHarm(c: string[], redirects: Cmd["redirects"], cwd: string, pipeline: string): string | undefined {
  const name = base(c[0] ?? "");
  const args = c.slice(1).filter((a) => !a.startsWith("-"));
  if (DELETERS.has(name)) for (const a of args) { const p = lakePath(a, cwd); if (p) return `${name} ${p}`; }
  if (name === "find" && c.some((a) => a === "-delete" || a === "-exec" || a === "-execdir") && c.some((a) => a === "-delete" || DELETERS.has(base(a)))) {
    for (const a of args) { const p = lakePath(a, cwd); if (p) return `find ${p} -delete`; }
  }
  if (name === "xargs" && c.some((a) => DELETERS.has(base(a))) && pipeline.includes(LAKE)) return "xargs rm on lake paths";
  if (name === "mv") {
    const t = c.findIndex((a) => a === "-t" || a.startsWith("--target-directory"));
    const sources = t >= 0 ? args.filter((a) => a !== c[t + 1]) : args.slice(0, -1);
    for (const a of sources) { const p = lakePath(a, cwd); if (p) return `mv ${p} (moves it out of place)`; }
    const dest = t >= 0 ? c[t + 1] : args[args.length - 1];
    const p = dest ? lakePath(dest, cwd) : undefined;
    if (p && nonEmptyFile(p)) return `mv over ${p}`;
  }
  if (name === "dd") {
    for (const a of c.slice(1)) {
      if (!a.startsWith("of=") || c.some((x) => /^oflag=.*append/.test(x))) continue;
      const p = lakePath(a.slice(3), cwd);
      if (p && nonEmptyFile(p)) return `dd of=${p} overwrites it`;
    }
  }
  if (name === "tee" && !c.slice(1).some((a) => a === "--append" || /^-[a-z]*a/.test(a))) {
    for (const a of args) { const p = lakePath(a, cwd); if (p && nonEmptyFile(p)) return `tee ${p} truncates it`; }
  }
  if ((name === "cp" || name === "install") && !c.some((a) => a === "-n" || a === "--no-clobber" || /^-[a-zA-Z]*n/.test(a) && name === "cp")) {
    const t = c.findIndex((a) => a === "-t" || a.startsWith("--target-directory"));
    const tdir = t < 0 ? undefined : c[t].includes("=") ? c[t].split("=")[1] : c[t + 1];
    const files = args.filter((a) => a !== tdir && !a.startsWith("--target-directory"));
    const dest = tdir ?? files[files.length - 1];
    const sources = tdir ? files : files.slice(0, -1);
    const d = dest ? lakePath(dest, cwd) : undefined;
    if (d) {
      const targets = nonEmptyFile(d) ? [d] : sources.map((s) => join(d, base(s.replace(/\/+$/, "")))).filter(nonEmptyFile);
      if (targets.length) return `${name} over ${targets[0]}`;
    }
  }
  if (name === "cp" || name === "install" || name === "rsync") {
    if (name === "rsync" && c.some((a) => a.startsWith("--delete") || a === "--remove-source-files")) {
      for (const a of args) { const p = lakePath(a, cwd); if (p) return `rsync --delete ${p}`; }
    }
  }
  for (const r of redirects) {
    if (!r.op.includes(">") || r.op.includes(">>")) continue;
    const p = lakePath(r.target, cwd);
    if (p && nonEmptyFile(p)) return `'${r.op}' truncates ${p}`;
  }
  return undefined;
}

// 4. git remotes
function gitRemote(c: string[]): string | undefined {
  if (base(c[0] ?? "") !== "git") return undefined;
  let i = 1;
  while (i < c.length && c[i].startsWith("-")) i += ["-C", "-c", "--git-dir", "--work-tree"].includes(c[i]) ? 2 : 1;
  const sub = c[i];
  if (sub === "remote" && ["add", "set-url", "remove", "rm", "rename"].includes(c[i + 1] ?? "")) return `git remote ${c[i + 1]}`;
  if (sub === "config" && c.slice(i + 1).some((a) => /^remote\..+\.(url|pushurl)$/i.test(a)) && !c.includes("--get") && !c.includes("--get-all") && c.slice(i + 1).filter((a) => !a.startsWith("-")).length > 1) return "git config remote.*.url";
  return undefined;
}

const REASON = {
  ssh: "guard: this command connects to company-app-vps, the machine you run on (machine AGENTS.md: never ssh to it). Run the command here directly.",
  sleep: "guard: this waits in the foreground (sleep >= 30s, or sleep in a while/until loop). Start the slow thing with the background tool and end your turn; its exit report arrives as your next message. Never poll.",
  lake: "guard: this deletes, moves or overwrites data under /mnt/data/lake, the owner's data. Ask the owner first, naming the exact paths; write new results to a new path instead.",
  spawn: "guard: this brief names no stop on spend and no exit for 'no answer' (retro 2026-11-18 C1, C3: a series and a research pass ran ~80M and ~29M tokens with neither). Add to each task: the decision it feeds, a cap on spend (e.g. 'Cap: 3 rounds' / '20 searches' / 'stop if Claude weekly >35%'; a cap on spend, not on findings), and the no-answer exit (e.g. 'No answer: if no source settles it, say so and stop'). A plain lookup may say 'Cap: none (lookup)'.",
  remote: "guard: this changes a git remote, which is the owner's call. Ask the owner first, naming the repo and the new URL; push and fetch to the existing remotes are fine.",
};

// 5. spawn briefs: a stop on spend, or a "no answer" exit
const NUM = String.raw`~?\$?\d[\d.,]*\s*[kKmM]?`;
const UNIT = String.raw`(?:%|tokens?|tok|calls?|rounds?|searches|passes|runs?|attempts?|tries|iterations?|min(?:ute)?s?|h(?:ou)?rs?|h|spawns?|helpers?|agents?|quer(?:y|ies)|fetch(?:es)?|requests?|turns?|cycles?|arms?|variants?|replays?|dollars?|USD)\b`;
const STOP = [
  // "Cap: 40 tool calls", "capped at 750 calls", "Cap: none (lookup)", `--cap-hours 12`; a word or file cap is not one
  new RegExp(String.raw`\bcap(?:s|ped)?\b\s*(?::|at|of|is|to)?\s*(?:none\b|${NUM}\s*(?:[A-Za-z-]+\s+){0,2}${UNIT})|--cap-[a-z]+`, "i"),
  /\b(?:stop|halt|give up|abort|bail out|kill it)\b[^.\n]{0,60}?(?:\bif\b|\bwhen\b|\bonce\b|\bafter\b|\bat\b\s*\d|\d+\s*%)/i,
  new RegExp(String.raw`(?:\bat most|\bno more than|\bmax(?:imum)?(?: of)?|\bup to|≤|<=|\bwithin|\blimit(?:ed)? to|\bbudget(?: of)?)\s*${NUM}\s*(?:[A-Za-z-]+\s+){0,2}${UNIT}`, "i"),
  new RegExp(String.raw`${NUM}\s*(?:[A-Za-z-]+\s+){0,2}${UNIT}\s*(?:max(?:imum)?|total|at most|cap|budget)\b`, "i"),
  /\b(?:weekly|quota|usage|limit)\b[^.\n]{0,30}?(?:>=?|≥|\bover|\babove|\bpast|\breach(?:es)?|\bhits?)\s*\d+\s*%/i,
  /\bquota\b[^\n]{0,120}?(?:>=?|≥)\s*\d+\s*%/i, // "quota-claude.sh; if rc=1 (>=99%), ... stopped"
  /\b(?:time-?box(?:ed)?|wall[- ]?time|deadline|stop rule|kill (?:if|when|rule|clause))/i,
];
const NO_ANSWER = [
  /\bno (?:defensible |clear |good |firm |single |real )?(?:answer|pick|winner|verdict)\b/i,
  /\b(?:if|when)\b[^.\n]{0,60}?\b(?:not found|no evidence|nothing (?:is )?found|(?:can(?:'|no)?t|cannot|could not) be (?:found|answered|settled|decided|shown)|unanswerable|is unknown|does not exist)/i,
  /\bsay (?:so|that)\b[^.\n]{0,20}\band stop\b/i,
  /\breport (?:it |that )?(?:as )?(?:unknown|open|unsettled|unanswered)\b/i,
];
/** The words in a brief that name its stop or no-answer exit, or undefined when it has none. */
export function briefStop(text: string): string | undefined {
  // "stop if the ChatGPT limit hits" is the provider's wall, which stops the run anyway; not a cap (washer v2, retro C3)
  text = text.replace(/[^.\n]*\blimit\s+(?:hits|is hit|is reached|stops you)[^.\n]*/gi, "");
  for (const r of [...STOP, ...NO_ANSWER]) { const m = r.exec(text); if (m) return m[0]; }
  return undefined;
}
/** The refusal reason for a spawn call, or undefined when every task names a stop or a no-answer exit. */
export function checkSpawn(input: unknown): string | undefined {
  const tasks = (input as { tasks?: unknown })?.tasks;
  if (!Array.isArray(tasks)) return undefined;
  const bare = tasks.map((t, i) => ({ t: t as { task?: unknown; title?: unknown }, i }))
    .filter(({ t }) => briefStop(`${t?.task ?? ""}`) === undefined)
    .map(({ t, i }) => `${t?.title ?? `task ${i + 1}`}`);
  if (!bare.length) return undefined;
  return `${REASON.spawn} (no stop in: ${bare.map((t) => JSON.stringify(t)).join(", ")})`;
}

/** The refusal reason for a command, or undefined when it may run. */
export function check(command: string, cwd = process.cwd(), depth = 0): string | undefined {
  if (depth > 4) return undefined;
  const cmds = parse(command);
  let dir = cwd;
  let loop = 0;
  const loopRe = /^(while|until)$/;
  for (const cmd of cmds) {
    const words = cmd.words;
    if (words.length && loopRe.test(words[0])) loop++;
    const { words: c, chdir } = unwrap(loopRe.test(words[0] ?? "") ? words.slice(1) : words);
    if (c[0] === "done" && loop > 0) { loop--; continue; }
    if (c[0] === "cd" || c[0] === "pushd") {
      let idx = 1;
      while (idx < c.length && c[idx].startsWith("-") && c[idx] !== "-") {
        if (c[idx++] === "--") break;
      }
      if (c[idx]) dir = resolve(dir, c[idx].replace(/^~(?=$|\/)/, homedir()));
      continue;
    }
    const cmdDir = chdir ? resolve(dir, chdir.replace(/^~(?=$|\/)/, homedir())) : dir;
    if (sshToSelf(c)) return REASON.ssh;
    const t = sleepTotal(c);
    if (t >= 30) return `${REASON.sleep} (sleep ${c.slice(1).join(" ")})`;
    if (t >= 0 && loop > 0) return `${REASON.sleep} (sleep inside a loop)`;
    const harm = lakeHarm(c, cmd.redirects, cmdDir, command);
    if (harm) return `${REASON.lake} (${harm})`;
    const remote = gitRemote(c);
    if (remote) return `${REASON.remote} (${remote})`;
    for (const script of inner(words)) { const r = check(script, cmdDir, depth + 1); if (r) return r; }
    if (REMOTE.has(base(c[0] ?? "")) && base(c[0]) === "ssh") {
      // a remote command string may itself reach back here; checked as text
      const rest = c.slice(1).filter((a) => !a.startsWith("-"));
      if (rest.length > 1) { const r = check(rest.slice(1).join(" "), "/", depth + 1); if (r === REASON.ssh) return r; }
    }
  }
  return undefined;
}

export default function (pi: ExtensionAPI) {
  pi.on("tool_call", async (event, ctx) => {
    if (event.toolName !== "bash" && event.toolName !== "spawn") return;
    const spawn = event.toolName === "spawn";
    const command = spawn ? JSON.stringify(event.input) : String((event.input as { command?: unknown }).command ?? "");
    let reason: string | undefined;
    try {
      reason = spawn ? checkSpawn(event.input) : check(command, ctx?.cwd ?? process.cwd());
    } catch (error) {
      // A parser bug must not stop ordinary work, but it must be seen: log it as unchecked.
      try { mkdirSync(dirname(LOG), { recursive: true }); appendFileSync(LOG, JSON.stringify({ ts: new Date().toISOString(), event: "unchecked", command: command.slice(0, 500), error: String(error).slice(0, 200) }) + "\n"); } catch { /* nothing more to do */ }
      return;
    }
    if (!reason) return;
    try {
      mkdirSync(dirname(LOG), { recursive: true });
      appendFileSync(LOG, JSON.stringify({ ts: new Date().toISOString(), cwd: ctx?.cwd, command: command.slice(0, 500), reason }) + "\n");
    } catch { /* the refusal stands without the log */ }
    return { block: true, reason };
  });
}
