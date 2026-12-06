/**
 * guard: refuse bash commands whose error the machine can see in the command text.
 *
 * Portable, config-driven shell guard (reads `protected_paths` and `self_hosts` from
 * $SKILLS_POLICY_CONFIG / ~/.config/skills/policy.json or GUARD_PROTECTED_PATHS /
 * GUARD_SELF_HOSTS env vars; zero hardcoded hostnames or data paths).
 *
 *  1. ssh/scp/sftp/rsync/mosh to the current machine (localhost, ::1, 0.0.0.0, hostname,
 *     local interface IPs, and configured self_hosts).
 *  2. Foreground sleep >= 30s (single, chained total, or >= 30s cumulative within a 120s
 *     session window), any sleep inside a while/until loop, or read -t >= 30 / inline
 *     time.sleep(>=30) / setTimeout(>=30000).
 *  3. Destructive/overwrite operations targeting any configured protected_paths or ancestor.
 *  4. `git remote add|set-url|remove|rm|rename` and `git config remote.*.url`.
 *  5. `spawn` brief without a spend cap or no-answer exit.
 *  6. `git worktree add` (use `git clone -q --shared` in /tmp with cleanup instead).
 *  7. Broad shared-temp wildcard delete (`rm /tmp/*`, `rm /tmp/tmp.*`).
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { appendFileSync, mkdirSync, readFileSync, realpathSync, statSync } from "node:fs";
import { homedir, hostname, networkInterfaces } from "node:os";
import { dirname, isAbsolute, join, normalize, resolve } from "node:path";

const LOG = join(homedir(), ".local", "state", "guard.jsonl");

function readPolicyJson(): Record<string, any> {
  const cfgPath = process.env.SKILLS_POLICY_CONFIG || join(homedir(), ".config", "skills", "policy.json");
  try {
    const raw = JSON.parse(readFileSync(cfgPath, "utf8"));
    return raw && typeof raw === "object" ? raw : {};
  } catch {
    return {};
  }
}

export function protectedPaths(): string[] {
  const out = new Set<string>();
  const cfg = readPolicyJson();
  if (Array.isArray(cfg.protected_paths)) {
    for (const p of cfg.protected_paths) {
      if (typeof p === "string" && p.trim()) {
        out.add(normalize(p.trim().replace(/^~(?=$|\/)/, homedir())).replace(/\/+$/, "") || "/");
      }
    }
  }
  const envRaw = process.env.GUARD_PROTECTED_PATHS || process.env.SKILLS_PROTECTED_PATHS || "";
  for (const part of envRaw.split(",")) {
    if (part.trim()) {
      out.add(normalize(part.trim().replace(/^~(?=$|\/)/, homedir())).replace(/\/+$/, "") || "/");
    }
  }
  return [...out];
}

export function selfHosts(): Set<string> {
  const hosts = new Set(["localhost", "::1", "0.0.0.0", hostname().toLowerCase()]);
  try {
    for (const list of Object.values(networkInterfaces())) {
      for (const a of list ?? []) hosts.add(a.address.toLowerCase());
    }
  } catch { /* local names above still hold */ }
  const cfg = readPolicyJson();
  if (Array.isArray(cfg.self_hosts)) {
    for (const h of cfg.self_hosts) {
      if (typeof h === "string" && h.trim()) hosts.add(h.trim().toLowerCase());
    }
  }
  const envRaw = process.env.GUARD_SELF_HOSTS || process.env.SKILLS_SELF_HOSTS || "";
  for (const part of envRaw.split(",")) {
    if (part.trim()) hosts.add(part.trim().toLowerCase());
  }
  return hosts;
}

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
      if (op.includes("&")) {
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
        const split = name === "env" ? (/^--split-string(?:=([\s\S]*))?$/.exec(flag) ?? /^-[iv0]*S([\s\S]*)$/.exec(flag)) : null;
        if (split) {
          const text = split[1] || (w.length ? w.shift()! : "");
          w = [...(parse(text)[0]?.words ?? []), ...w];
          break;
        }
        if (takesArg?.has(flag) && w.length) w.shift();
      }
      if (name === "timeout" && w.length) w.shift();
      continue;
    }
    if (w.length && (w[0] === "do" || w[0] === "then" || w[0] === "else" || w[0] === "!")) { w.shift(); continue; }
    return { words: w, chdir };
  }
}
const core = (words: string[]) => unwrap(words).words;
const base = (w: string) => w.split("/").pop() ?? w;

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
function sshToSelf(c: string[], selfSet: Set<string>): boolean {
  if (!REMOTE.has(base(c[0] ?? ""))) return false;
  const name = base(c[0]);
  const args = c.slice(1);
  for (let k = 0; k < args.length; k++) {
    const a = args[k];
    const opt = a === "-o" ? args[++k] ?? "" : a.startsWith("-o") ? a.slice(2) : undefined;
    if (opt !== undefined) {
      const m = /^\s*hostname\s*[=\s]\s*(\S+)/i.exec(opt);
      if (m && (selfSet.has(hostOf(m[1])) || hostOf(m[1]).startsWith("127."))) return true;
      continue;
    }
    if (a.startsWith("-")) continue;
    const h = hostOf(a);
    if (selfSet.has(h) || h.startsWith("127.")) {
      if (name === "ssh" || name === "mosh" || name === "autossh" || a.includes(":") || a.includes("@")) return true;
    }
  }
  return false;
}

// 2. sleep & inline polling substitutes
function seconds(arg: string): number {
  if (arg === "infinity" || arg === "inf") return Infinity;
  const m = /^(\d*\.?\d+)([smhd]?)$/.exec(arg);
  if (!m) return 0;
  return Number(m[1]) * ({ "": 1, s: 1, m: 60, h: 3600, d: 86400 } as Record<string, number>)[m[2]];
}
function sleepTotal(c: string[]): number {
  const name = base(c[0] ?? "");
  if (name === "sleep") return c.slice(1).reduce((s, a) => s + seconds(a), 0);
  if (name === "read") {
    for (let i = 1; i < c.length; i++) {
      const a = c[i];
      if (a === "-t" && c[i + 1]) return seconds(c[i + 1]);
      if (/^-[a-zA-Z]*t(\d*\.?\d+)$/.test(a)) return Number(a.replace(/^-[a-zA-Z]*t/, ""));
    }
  }
  if (/^(python3?|pypy3?)$/.test(name)) {
    const idx = c.findIndex((a, k) => k > 0 && a === "-c");
    const code = idx > 0 ? c[idx + 1] ?? "" : "";
    let total = 0;
    for (const m of code.matchAll(/\bsleep\s*\(\s*(\d*\.?\d+)\s*\)/g)) total += Number(m[1]);
    if (total > 0) return total;
  }
  if (/^(node|bun|deno)$/.test(name)) {
    const idx = c.findIndex((a, k) => k > 0 && (a === "-e" || a === "--eval"));
    const code = idx > 0 ? c[idx + 1] ?? "" : "";
    let total = 0;
    for (const m of code.matchAll(/\bsetTimeout\s*\([^,]+,\s*(\d+)\s*\)/g)) total += Number(m[1]) / 1000;
    if (total > 0) return total;
  }
  return -1;
}
export function commandSleepSeconds(command: string, depth = 0): number {
  if (depth > 4) return 0;
  let total = 0;
  for (const cmd of parse(command)) {
    const words = cmd.words;
    const { words: c } = unwrap(/^(while|until)$/.test(words[0] ?? "") ? words.slice(1) : words);
    const t = sleepTotal(c);
    if (t > 0) total += t;
    for (const script of inner(words)) total += commandSleepSeconds(script, depth + 1);
  }
  return total;
}
export type SleepWindow = { ts: number; secs: number }[];
export function trackSessionSleep(command: string, window: SleepWindow, nowMs = Date.now(), windowMs = 120_000): string | undefined {
  const secs = commandSleepSeconds(command);
  if (secs <= 0) return undefined;
  const cutoff = nowMs - windowMs;
  while (window.length && window[0].ts < cutoff) window.shift();
  const sum = window.reduce((s, e) => s + e.secs, 0) + secs;
  if (sum >= 30) return `${REASON.sleep} (cumulative ${Math.round(sum)}s sleep in ${windowMs / 1000}s window)`;
  window.push({ ts: nowMs, secs });
  return undefined;
}

// 3. protected data paths (configured via policy.json or GUARD_PROTECTED_PATHS)
function protectedPathMatch(arg: string, cwd: string, roots: string[]): string | undefined {
  if (!roots.length || !arg || arg.startsWith("-")) return undefined;
  const expanded = arg.replace(/^~(?=$|\/)/, homedir());
  if (/[$`]/.test(expanded) && !roots.some((r) => expanded.includes(r))) return undefined;
  let p = normalize(isAbsolute(expanded) ? expanded : resolve(cwd, expanded)).replace(/\/+$/, "") || "/";
  p = p.replace(/\*.*$/, "").replace(/\/+$/, "") || "/";
  try { p = realpathSync(p); } catch { try { p = join(realpathSync(dirname(p)), p.split("/").pop()!); } catch { /* keep normalized path */ } }
  for (const root of roots) {
    if (p === root || p.startsWith(root + "/")) return p;
    if (root.startsWith(p === "/" ? "/" : p + "/")) return p;
  }
  return undefined;
}
function nonEmptyFile(p: string): boolean {
  try { const s = statSync(p); return s.isFile() && s.size > 0; } catch { return false; }
}
const DELETERS = new Set(["rm", "rmdir", "unlink", "shred", "truncate", "srm"]);
function protectedHarm(c: string[], redirects: Cmd["redirects"], cwd: string, pipeline: string, roots: string[]): string | undefined {
  if (!roots.length) return undefined;
  const name = base(c[0] ?? "");
  const args = c.slice(1).filter((a) => !a.startsWith("-"));
  if (DELETERS.has(name)) for (const a of args) { const p = protectedPathMatch(a, cwd, roots); if (p) return `${name} ${p}`; }
  if (name === "find" && c.some((a) => a === "-delete" || a === "-exec" || a === "-execdir") && c.some((a) => a === "-delete" || DELETERS.has(base(a)))) {
    for (const a of args) { const p = protectedPathMatch(a, cwd, roots); if (p) return `find ${p} -delete`; }
  }
  if (name === "xargs" && c.some((a) => DELETERS.has(base(a))) && roots.some((r) => pipeline.includes(r))) return "xargs rm on protected paths";
  if (name === "mv") {
    const t = c.findIndex((a) => a === "-t" || a.startsWith("--target-directory"));
    const sources = t >= 0 ? args.filter((a) => a !== c[t + 1]) : args.slice(0, -1);
    for (const a of sources) { const p = protectedPathMatch(a, cwd, roots); if (p) return `mv ${p} (moves it out of place)`; }
    const dest = t >= 0 ? c[t + 1] : args[args.length - 1];
    const p = dest ? protectedPathMatch(dest, cwd, roots) : undefined;
    if (p && nonEmptyFile(p)) return `mv over ${p}`;
  }
  if (name === "dd") {
    for (const a of c.slice(1)) {
      if (!a.startsWith("of=") || c.some((x) => /^oflag=.*append/.test(x))) continue;
      const p = protectedPathMatch(a.slice(3), cwd, roots);
      if (p && nonEmptyFile(p)) return `dd of=${p} overwrites it`;
    }
  }
  if (name === "tee" && !c.slice(1).some((a) => a === "--append" || /^-[a-z]*a/.test(a))) {
    for (const a of args) { const p = protectedPathMatch(a, cwd, roots); if (p && nonEmptyFile(p)) return `tee ${p} truncates it`; }
  }
  if ((name === "cp" || name === "install") && !c.some((a) => a === "-n" || a === "--no-clobber" || /^-[a-zA-Z]*n/.test(a) && name === "cp")) {
    const t = c.findIndex((a) => a === "-t" || a.startsWith("--target-directory"));
    const tdir = t < 0 ? undefined : c[t].includes("=") ? c[t].split("=")[1] : c[t + 1];
    const files = args.filter((a) => a !== tdir && !a.startsWith("--target-directory"));
    const dest = tdir ?? files[files.length - 1];
    const sources = tdir ? files : files.slice(0, -1);
    const d = dest ? protectedPathMatch(dest, cwd, roots) : undefined;
    if (d) {
      const targets = nonEmptyFile(d) ? [d] : sources.map((s) => join(d, base(s.replace(/\/+$/, "")))).filter(nonEmptyFile);
      if (targets.length) return `${name} over ${targets[0]}`;
    }
  }
  if (name === "rsync" && c.some((a) => a.startsWith("--delete") || a === "--remove-source-files")) {
    for (const a of args) { const p = protectedPathMatch(a, cwd, roots); if (p) return `rsync --delete ${p}`; }
  }
  for (const r of redirects) {
    if (!r.op.includes(">") || r.op.includes(">>")) continue;
    const p = protectedPathMatch(r.target, cwd, roots);
    if (p && nonEmptyFile(p)) return `'${r.op}' truncates ${p}`;
  }
  return undefined;
}

// 4. git remotes & 6. git worktree add
function gitSub(c: string[]): { sub?: string; rest: string[] } {
  if (base(c[0] ?? "") !== "git") return { rest: [] };
  let i = 1;
  while (i < c.length && c[i].startsWith("-")) i += ["-C", "-c", "--git-dir", "--work-tree"].includes(c[i]) ? 2 : 1;
  return { sub: c[i], rest: c.slice(i + 1) };
}
function gitRemote(c: string[]): string | undefined {
  const { sub, rest } = gitSub(c);
  if (sub === "remote" && ["add", "set-url", "remove", "rm", "rename"].includes(rest[0] ?? "")) return `git remote ${rest[0]}`;
  if (sub === "config" && rest.some((a) => /^remote\..+\.(url|pushurl)$/i.test(a)) && !c.includes("--get") && !c.includes("--get-all") && rest.filter((a) => !a.startsWith("-")).length > 1) return "git config remote.*.url";
  return undefined;
}
function gitWorktreeAdd(c: string[]): boolean {
  const { sub, rest } = gitSub(c);
  return sub === "worktree" && rest[0] === "add";
}
function broadTmpDelete(c: string[], cwd: string): string | undefined {
  const name = base(c[0] ?? "");
  if (!DELETERS.has(name)) return undefined;
  for (const a of c.slice(1)) {
    if (!a || a.startsWith("-")) continue;
    const p = normalize(isAbsolute(a) ? a : resolve(cwd, a)).replace(/\/+$/, "");
    if (/^\/(?:var\/)?tmp(?:\/(?:\*|\.\*|tmp\.\*))?$/.test(p)) return `${name} ${a}`;
  }
  return undefined;
}

const REASON = {
  ssh: "guard: this command connects to the current host via ssh/scp/rsync. Fix: run the command directly on this host.",
  sleep: "guard: this waits in the foreground (sleep >= 30s, chained/repeated sleeps, or sleep in a while/until loop). Fix: run the slow command synchronously with a timeout, use `gh run watch`, or run it in the background.",
  protectedPath: "guard: this deletes, moves or overwrites data under a configured protected path. Fix: write new results to a new path or ask the owner first, naming the exact path.",
  spawn: "guard: this brief names no stop on spend and no exit for 'no answer'. Fix: add a spend cap (e.g. 'Cap: 3 rounds' / '20 calls' / 'Cap: none (lookup)') and a no-answer exit to each task.",
  remote: "guard: this changes a git remote, which is the owner's call. Fix: ask the owner first, naming the repo and new URL; push/fetch on existing remotes is fine.",
  worktree: "guard: `git worktree add` is disallowed. Fix: use `git clone -q --shared <repo> /tmp/<task-dir>` and remove it when done.",
  tmpglob: "guard: broad wildcard delete in shared /tmp may wipe another concurrent agent's mktemp directory. Fix: delete only your task-specific prefix (e.g. /tmp/cand-foo).",
};

// 5. spawn briefs: a stop on spend, or a "no answer" exit
const NUM = String.raw`~?\$?\d[\d.,]*\s*[kKmM]?`;
const UNIT = String.raw`(?:%|tokens?|tok|calls?|rounds?|searches|passes|runs?|attempts?|tries|iterations?|min(?:ute)?s?|h(?:ou)?rs?|h|spawns?|helpers?|agents?|quer(?:y|ies)|fetch(?:es)?|requests?|turns?|cycles?|arms?|variants?|replays?|dollars?|USD)\b`;
const STOP = [
  new RegExp(String.raw`\bcap(?:s|ped)?\b\s*(?::|at|of|is|to)?\s*(?:none\b|${NUM}\s*(?:[A-Za-z-]+\s+){0,2}${UNIT})|--cap-[a-z]+`, "i"),
  /\b(?:stop|halt|give up|abort|bail out|kill it)\b[^.\n]{0,60}?(?:\bif\b|\bwhen\b|\bonce\b|\bafter\b|\bat\b\s*\d|\d+\s*%)/i,
  new RegExp(String.raw`(?:\bat most|\bno more than|\bmax(?:imum)?(?: of)?|\bup to|≤|<=|\bwithin|\blimit(?:ed)? to|\bbudget(?: of)?)\s*${NUM}\s*(?:[A-Za-z-]+\s+){0,2}${UNIT}`, "i"),
  new RegExp(String.raw`${NUM}\s*(?:[A-Za-z-]+\s+){0,2}${UNIT}\s*(?:max(?:imum)?|total|at most|cap|budget)\b`, "i"),
  /\b(?:weekly|quota|usage|limit)\b[^.\n]{0,30}?(?:>=?|≥|\bover|\babove|\bpast|\breach(?:es)?|\bhits?)\s*\d+\s*%/i,
  /\bquota\b[^\n]{0,120}?(?:>=?|≥)\s*\d+\s*%/i,
  /\b(?:time-?box(?:ed)?|wall[- ]?time|deadline|stop rule|kill (?:if|when|rule|clause))/i,
];
const NO_ANSWER = [
  /\bno (?:defensible |clear |good |firm |single |real )?(?:answer|pick|winner|verdict)\b/i,
  /\b(?:if|when)\b[^.\n]{0,60}?\b(?:not found|no evidence|nothing (?:is )?found|(?:can(?:'|no)?t|cannot|could not) be (?:found|answered|settled|decided|shown)|unanswerable|is unknown|does not exist)/i,
  /\bsay (?:so|that)\b[^.\n]{0,20}\band stop\b/i,
  /\breport (?:it |that )?(?:as )?(?:unknown|open|unsettled|unanswered)\b/i,
];
export function briefStop(text: string): string | undefined {
  text = text.replace(/[^.\n]*\blimit\s+(?:hits|is hit|is reached|stops you)[^.\n]*/gi, "");
  for (const r of [...STOP, ...NO_ANSWER]) { const m = r.exec(text); if (m) return m[0]; }
  return undefined;
}
export function checkSpawn(input: unknown): string | undefined {
  const tasks = (input as { tasks?: unknown })?.tasks;
  if (!Array.isArray(tasks)) return undefined;
  const bare = tasks.map((t, i) => ({ t: t as { task?: unknown; title?: unknown }, i }))
    .filter(({ t }) => briefStop(`${t?.task ?? ""}`) === undefined)
    .map(({ t, i }) => `${t?.title ?? `task ${i + 1}`}`);
  if (!bare.length) return undefined;
  return `${REASON.spawn} (no stop in: ${bare.map((t) => JSON.stringify(t)).join(", ")})`;
}

export function check(command: string, cwd = process.cwd(), depth = 0): string | undefined {
  if (depth > 4) return undefined;
  const selfSet = selfHosts();
  const roots = protectedPaths();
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
    if (sshToSelf(c, selfSet)) return REASON.ssh;
    const t = sleepTotal(c);
    if (t >= 30) return `${REASON.sleep} (sleep ${c.slice(1).join(" ")})`;
    if (t >= 0 && loop > 0) return `${REASON.sleep} (sleep inside a loop)`;
    const harm = protectedHarm(c, cmd.redirects, cmdDir, command, roots);
    if (harm) return `${REASON.protectedPath} (${harm})`;
    const remote = gitRemote(c);
    if (remote) return `${REASON.remote} (${remote})`;
    if (gitWorktreeAdd(c)) return REASON.worktree;
    const tmp = broadTmpDelete(c, cmdDir);
    if (tmp) return `${REASON.tmpglob} (${tmp})`;
    for (const script of inner(words)) { const r = check(script, cmdDir, depth + 1); if (r) return r; }
    if (REMOTE.has(base(c[0] ?? "")) && base(c[0]) === "ssh") {
      const rest = c.slice(1).filter((a) => !a.startsWith("-"));
      if (rest.length > 1) { const r = check(rest.slice(1).join(" "), "/", depth + 1); if (r === REASON.ssh) return r; }
    }
  }
  const totalSleep = commandSleepSeconds(command, depth);
  if (totalSleep >= 30) return `${REASON.sleep} (chained sleep total ${totalSleep}s)`;
  return undefined;
}

export default function (pi: ExtensionAPI) {
  const sleepWindow: SleepWindow = [];
  pi.on("tool_call", async (event, ctx) => {
    if (event.toolName !== "bash" && event.toolName !== "spawn") return;
    const spawn = event.toolName === "spawn";
    const command = spawn ? JSON.stringify(event.input) : String((event.input as { command?: unknown }).command ?? "");
    let reason: string | undefined;
    try {
      reason = spawn
        ? checkSpawn(event.input)
        : check(command, ctx?.cwd ?? process.cwd()) ?? trackSessionSleep(command, sleepWindow);
    } catch (error) {
      try { mkdirSync(dirname(LOG), { recursive: true }); appendFileSync(LOG, JSON.stringify({ ts: new Date().toISOString(), event: "unchecked", command: command.slice(0, 500), error: String(error).slice(0, 200) }) + "\n"); } catch { /* log best effort */ }
      return;
    }
    if (!reason) return;
    try {
      mkdirSync(dirname(LOG), { recursive: true });
      appendFileSync(LOG, JSON.stringify({ ts: new Date().toISOString(), cwd: ctx?.cwd, command: command.slice(0, 500), reason }) + "\n");
    } catch { /* log best effort */ }
    return { block: true, reason };
  });
}
