import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync, appendFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { homedir, hostname } from 'node:os';
import { DatabaseSync } from 'node:sqlite';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const optchatRoot = resolve(process.env.OPTCHAT_REPO ?? join(homedir(), 'Work/pi-optchat'));
const { register: registerTsx } = await import(pathToFileURL(join(optchatRoot, 'node_modules/tsx/dist/esm/api/index.mjs')).href);
registerTsx();
const optchatMod = rel => import(pathToFileURL(join(optchatRoot, rel)).href);

const [
  { Memory, readMemory },
  { describeOwner, holdProfile, lastProfile, loadConfig, memoryDirectory, profilePath, ProfileBusyError },
  { bytes, flat, head, mostDue, start },
  { searchPage, runPage },
  { readRun, runMessages },
  { runTranscript },
  { readConversation, withNotes },
  { deduplicate },
  { atomicWrite, storeFor },
] = await Promise.all([
  optchatMod('src/memory.ts'),
  optchatMod('src/profiles.ts'),
  optchatMod('src/core/memory.ts'),
  optchatMod('src/core/tools.ts'),
  optchatMod('src/runs.ts'),
  optchatMod('src/transcript.ts'),
  optchatMod('src/import/sources.ts'),
  optchatMod('src/import/job.ts'),
  optchatMod('src/store.ts'),
]);

const SELF_PATH = fileURLToPath(import.meta.url);

function parseArgs(argv) {
  const pos = [];
  const opts = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const eq = a.indexOf('=');
      if (eq >= 0) opts[a.slice(2, eq)] = a.slice(eq + 1);
      else if (i + 1 < argv.length && !argv[i + 1].startsWith('--')) opts[a.slice(2)] = argv[++i];
      else opts[a.slice(2)] = 'true';
    } else {
      pos.push(a);
    }
  }
  return { pos, opts };
}

function resolveProfile(explicit) {
  const name = explicit || process.env.OPTCHAT_PROFILE || lastProfile();
  if (!name) throw new Error('No OptChat profile specified and no ~/.optchat/last-profile found.');
  const dir = profilePath(name);
  if (!existsSync(dir)) throw new Error(`OptChat profile not found: ${name} (${dir})`);
  return { name, dir };
}

const syncDir = dir => join(dir, 'runs', 'agy-sync');
const queueFile = dir => join(syncDir(dir), 'queue.json');
const syncLogFile = dir => join(syncDir(dir), 'sync.log');
const syncLockDir = dir => join(syncDir(dir), 'sync.lock');

function logSync(dir, msg) {
  try {
    mkdirSync(syncDir(dir), { recursive: true, mode: 0o700 });
    const file = syncLogFile(dir);
    appendFileSync(file, `${new Date().toISOString()} ${msg}\n`);
    const st = statSync(file);
    if (st.size > 200_000) {
      const lines = readFileSync(file, 'utf8').split('\n').slice(-200);
      atomicWrite(file, lines.join('\n') + '\n');
    }
  } catch { /* logging never breaks execution */ }
}

function readQueue(dir) {
  const file = queueFile(dir);
  if (!existsSync(file)) return [];
  try {
    const parsed = JSON.parse(readFileSync(file, 'utf8'));
    return Array.isArray(parsed) ? parsed.filter(x => x && typeof x.id === 'string' && typeof x.file === 'string') : [];
  } catch {
    return [];
  }
}

function writeQueue(dir, items) {
  mkdirSync(syncDir(dir), { recursive: true, mode: 0o700 });
  atomicWrite(queueFile(dir), JSON.stringify(items, null, 2) + '\n');
}

function enqueueConversation(dir, item) {
  const items = readQueue(dir).filter(x => x.id !== item.id);
  items.push(item);
  writeQueue(dir, items);
}

/** Acquire a non-blocking directory lock for the background sync worker, cleaning up dead PIDs. */
function acquireSyncLock(dir) {
  mkdirSync(syncDir(dir), { recursive: true, mode: 0o700 });
  const lock = syncLockDir(dir);
  const pidFile = join(lock, 'pid');
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      mkdirSync(lock, { mode: 0o700 });
      writeFileSync(pidFile, String(process.pid));
      return () => { rmSync(lock, { recursive: true, force: true }); };
    } catch (err) {
      if (err?.code !== 'EEXIST') return undefined;
      try {
        const pid = Number(readFileSync(pidFile, 'utf8').trim());
        if (Number.isInteger(pid) && pid > 0) {
          process.kill(pid, 0);
          return undefined; // Worker still alive.
        }
      } catch (e) {
        if (e?.code !== 'ESRCH' && e?.code !== 'ENOENT') return undefined;
      }
      // Stale lock from a dead process; remove only if older than 2s to avoid racing a fresh creator.
      try {
        if (Date.now() - statSync(lock).mtimeMs > 2000) rmSync(lock, { recursive: true, force: true });
        else return undefined;
      } catch { return undefined; }
    }
  }
  return undefined;
}

/** Parse top-level length-delimited protobuf fields (same minimal decoder as pi-optchat/src/import/sources.ts). */
function protoFields(buf) {
  const fields = new Map();
  let i = 0;
  const varint = () => {
    let n = 0, shift = 1;
    for (;;) {
      const x = buf[i++];
      if (x === undefined) throw new Error('truncated');
      n += (x & 0x7f) * shift;
      shift *= 128;
      if (x < 0x80) return n;
    }
  };
  while (i < buf.length) {
    const key = varint(), wire = key % 8, field = Math.floor(key / 8);
    if (wire === 0) varint();
    else if (wire === 1) i += 8;
    else if (wire === 5) i += 4;
    else if (wire === 2) {
      const n = varint();
      if (!fields.has(field)) fields.set(field, buf.subarray(i, i + n));
      i += n;
    } else {
      throw new Error(`wire type ${wire}`);
    }
  }
  return fields;
}

function appRootsFromInput(input) {
  const roots = new Set();
  for (const p of [input.transcriptPath, input.artifactDirectoryPath]) {
    if (typeof p === 'string' && p) {
      const m = /^(.*?)[/\\]brain[/\\]/.exec(p);
      if (m) roots.add(m[1]);
    }
  }
  roots.add(join(homedir(), '.gemini/antigravity-cli'));
  return [...roots];
}

/** Check conversations/<id>.db field 5 (parent conversation id, set only on subagents). */
function isAgySubagent(input) {
  const id = typeof input.conversationId === 'string' ? input.conversationId : '';
  if (!id) return false;
  for (const root of appRootsFromInput(input)) {
    const dbPath = join(root, 'conversations', `${id}.db`);
    if (!existsSync(dbPath)) continue;
    let db;
    try {
      db = new DatabaseSync(dbPath, { readOnly: true });
      const row = db.prepare("SELECT data FROM trajectory_metadata_blob WHERE id = 'main'").get();
      if (row && row.data instanceof Uint8Array) {
        const parent = protoFields(row.data).get(5);
        if (parent && parent.length > 0) return true;
      }
      return false;
    } catch {
      // Fail open.
    } finally {
      db?.close();
    }
  }
  return false;
}

function readAgyTitle(roots, id) {
  for (const root of roots) {
    const file = join(root, 'annotations', `${id}.pbtxt`);
    if (!existsSync(file)) continue;
    try {
      const pbtxt = readFileSync(file, 'utf8');
      const quoted = /^\s*title\s*:\s*"((?:[^"\\]|\\.)*)"/m.exec(pbtxt)?.[1];
      if (!quoted) continue;
      const simple = { n: 10, t: 9, r: 13, a: 7, b: 8, f: 12, v: 11 }, out = [];
      for (let i = 0; i < quoted.length; i++) {
        if (quoted[i] !== '\\') { out.push(...Buffer.from(quoted[i])); continue; }
        const rest = quoted.slice(i + 1), octal = /^[0-7]{1,3}/.exec(rest)?.[0], hex = /^x([0-9a-fA-F]{1,2})/.exec(rest);
        if (octal) { out.push(parseInt(octal, 8)); i += octal.length; }
        else if (hex) { out.push(parseInt(hex[1], 16)); i += hex[0].length; }
        else { out.push(simple[rest[0]] ?? rest.charCodeAt(0)); i++; }
      }
      const title = Buffer.from(out).toString('utf8').trim();
      if (title) return title;
    } catch { /* ignore */ }
  }
  return undefined;
}

function fullTranscriptPath(input) {
  const id = typeof input.conversationId === 'string' ? input.conversationId : '';
  if (typeof input.transcriptPath === 'string' && input.transcriptPath) {
    const full = input.transcriptPath.replace(/transcript\.jsonl$/, 'transcript_full.jsonl');
    if (existsSync(full)) return full;
  }
  if (id) {
    for (const root of appRootsFromInput(input)) {
      const full = join(root, 'brain', id, '.system_generated/logs/transcript_full.jsonl');
      if (existsSync(full)) return full;
    }
  }
  return undefined;
}

function isAutomatedSession(input) {
  const cwd = typeof input.cwd === 'string' ? resolve(input.cwd) : '';
  const workspaces = Array.isArray(input.workspacePaths) ? input.workspacePaths.filter(w => typeof w === 'string').map(w => resolve(w)) : [];
  const paths = workspaces.length ? workspaces : cwd ? [cwd] : [];
  if (paths.length && paths.every(p => p === '/tmp' || p.startsWith('/tmp/'))) return true;
  const prompt = typeof input.lastUserInput === 'string' ? input.lastUserInput.trimStart() : '';
  if (prompt.startsWith('REPLAY MODE')) return true;
  return false;
}

const DEFAULT_VIEW_MAX_KB = 16;

function resolveViewMaxBytes(opts = {}) {
  const raw = opts['max-kb'] ?? process.env.OPTCHAT_VIEW_MAX_KB;
  if (raw === '0' || raw === 'full' || raw === 'off') return Infinity;
  const kb = raw !== undefined ? Number(raw) : DEFAULT_VIEW_MAX_KB;
  if (!Number.isFinite(kb) || kb <= 0) return DEFAULT_VIEW_MAX_KB * 1024;
  return Math.floor(kb * 1024);
}

/** Fold older sibling pairs using OptChat's own `mostDue` rule until the rendered view fits within `maxBytes` (read-only; never mutates stored view.json). */
function foldPartsToBudget(mem, maxBytes) {
  const parts = mem.view.map(p => ({ ...p }));
  if (!Number.isFinite(maxBytes) || maxBytes <= 0) return parts;
  const total = mem.entries().length;
  const lineSize = p => bytes(`${start(p)}+${2 ** p.l}|\n`) + (mem.node(p)?.size ?? 29);
  let size = 14 + parts.reduce((acc, p) => acc + lineSize(p), 0);
  while (size > maxBytes) {
    const best = mostDue(parts, total, p => !!mem.node(p));
    if (best < 0) break;
    const a = parts[best], b = parts[best + 1], parent = { l: a.l + 1, i: a.i / 2 };
    size += lineSize(parent) - lineSize(a) - lineSize(b);
    parts.splice(best, 2, parent);
  }
  return parts;
}

/** Render OptChat view folded to `maxBytes`, expanding any trailing unsummarized leaf lines inline up to `tailBudget` bytes so new chats never wait on the compactor. */
function renderWithLiveTail(mem, tailBudget, maxBytes = DEFAULT_VIEW_MAX_KB * 1024) {
  const parts = foldPartsToBudget(mem, maxBytes);
  const unbuiltLeafIndices = [];
  for (let idx = parts.length - 1; idx >= 0; idx--) {
    const p = parts[idx];
    if (p.l === 0 && !mem.node(p)) unbuiltLeafIndices.push(idx);
    else if (unbuiltLeafIndices.length) break;
  }
  const inlineText = new Map();
  let used = 0;
  for (const idx of unbuiltLeafIndices) {
    const p = parts[idx];
    const entry = mem.root[p.i];
    if (!entry) continue;
    const raw = `${head(entry)}: ${flat(mem.text(p.i))}`;
    const remaining = tailBudget - used;
    if (remaining <= 128) break;
    const clipped = Buffer.byteLength(raw) <= remaining ? raw : raw.slice(0, Math.max(128, Math.floor(remaining * 0.9))) + '… [use optchat-mem zoom ' + p.i + ' 1]';
    inlineText.set(idx, clipped);
    used += Buffer.byteLength(clipped);
  }
  const lines = parts.map((p, idx) => {
    const body = inlineText.get(idx) ?? flat(mem.summary(p) ?? '(not summarized yet: zoom it)');
    return `${start(p)}+${2 ** p.l}|${body}`;
  });
  return { view: `<chat>\n${lines.join('\n')}\n</chat>`, remainingBudget: Math.max(0, tailBudget - used), partsCount: parts.length };
}

/** Read any queued agy turns that haven't landed in OptChat memory yet (e.g. opened right after Stop, or while Pi holds the lock). */
async function renderQueuedTail(dir, mem, budget) {
  if (budget < 256) return '';
  const queue = readQueue(dir);
  if (!queue.length) return '';
  const existing = mem.entries();
  const pendingEntries = [];
  for (const item of queue) {
    if (!existsSync(item.file)) continue;
    try {
      const info = statSync(item.file);
      const conv = {
        source: 'agy',
        id: item.id,
        file: item.file,
        title: item.title || item.id,
        project: item.project || '',
        date: item.queuedAt || info.mtime.toISOString(),
        size: info.size,
      };
      const parsed = await readConversation(conv);
      const { added } = deduplicate(existing, parsed.entries);
      pendingEntries.push(...added);
    } catch { /* ignore transient read errors */ }
  }
  if (!pendingEntries.length) return '';
  // Keep newest turns within budget.
  const kept = [];
  let used = 0;
  for (let i = pendingEntries.length - 1; i >= 0; i--) {
    const e = pendingEntries[i];
    const line = `[PENDING ${e.date.slice(0, 10)}] ${e.kind}: ${flat(e.text)}`;
    const remaining = budget - used;
    if (remaining <= 128) break;
    const clipped = Buffer.byteLength(line) <= remaining ? line : line.slice(0, Math.max(128, Math.floor(remaining * 0.9))) + '…';
    kept.push(clipped);
    used += Buffer.byteLength(clipped);
  }
  kept.reverse();
  return `\n[Recent agy turns still syncing to OptChat in background]\n${kept.join('\n')}\n`;
}

async function runSessionStartHook(explicitProfile, opts = {}) {
  if (process.env.OPTCHAT_AGY_HOOK === '0' || process.env.OPTCHAT_AGY_HOOK === 'false') {
    process.stdout.write('{}\n');
    return;
  }
  let input = {};
  try {
    const raw = readFileSync(0, 'utf8').trim();
    if (raw) input = JSON.parse(raw);
  } catch {
    process.stdout.write('{}\n');
    return;
  }
  if (isAutomatedSession(input) || isAgySubagent(input)) {
    process.stdout.write('{}\n');
    return;
  }
  try {
    const { name, dir } = resolveProfile(explicitProfile);
    const config = loadConfig(dir);
    const maxBytes = resolveViewMaxBytes(opts);
    const tailBudget = Math.min(Math.max(4096, (config.previousExchangeKB ?? 16) * 1024), Number.isFinite(maxBytes) ? Math.max(4096, Math.floor(maxBytes / 2)) : Infinity);
    const mem = await readMemory(memoryDirectory(dir));
    const { view, remainingBudget } = renderWithLiveTail(mem, tailBudget, maxBytes);
    const queuedTail = await renderQueuedTail(dir, mem, remainingBudget);
    const entries = mem.entries();
    const last = entries.at(-1);
    const header = [
      `[OptChat shared memory snapshot · profile: ${name} · ${entries.length} entries · latest: ${last?.date ?? 'empty'}]`,
      'This is your shared OptChat summary tree (newest lines at the bottom). Finished turns in this chat auto-sync back into OptChat in the background.',
      'To inspect details behind any line `id+n|...` or search original messages, run via shell:',
      '  optchat-mem zoom <id> [n]      # expand id+n into its two children, or n=1 for the full original message',
      '  optchat-mem zoom <run-id>      # read a Pi subagent transcript by 8-char id',
      '  optchat-mem search "<query>"   # search all original messages, newest first',
      '  optchat-mem date <id>          # timestamp of message id',
      '',
    ].join('\n');

    // Antigravity truncates any single injected systemMessage around ~48 KB (measured).
    // Split on newline boundaries into <= 42 KB steps so the entire bounded OptChat view arrives intact.
    const MAX_STEP_BYTES = 42_000;
    const body = view + queuedTail;
    const chunks = [];
    let cur = header;
    for (const line of body.split('\n')) {
      const piece = (cur ? '\n' : '') + line;
      if (cur && Buffer.byteLength(cur) + Buffer.byteLength(piece) > MAX_STEP_BYTES) {
        chunks.push(cur);
        cur = line;
      } else {
        cur += piece;
      }
    }
    if (cur) chunks.push(cur);
    const total = chunks.length;
    const injectSteps = chunks.map((text, idx) => ({
      systemMessage: {
        systemMessage: total > 1 ? `[OptChat memory part ${idx + 1}/${total}]\n${text}` : text,
      },
    }));
    process.stdout.write(JSON.stringify({ injectSteps }) + '\n');
  } catch {
    // Fail open: never block Antigravity session startup if OptChat files are missing or mid-write.
    process.stdout.write('{}\n');
  }
}

function runStopHook(explicitProfile) {
  const allow = () => process.stdout.write('{"decision":"allow"}\n');
  if (process.env.OPTCHAT_AGY_HOOK === '0' || process.env.OPTCHAT_AGY_HOOK === 'false') {
    allow();
    return;
  }
  let input = {};
  try {
    const raw = readFileSync(0, 'utf8').trim();
    if (raw) input = JSON.parse(raw);
  } catch {
    allow();
    return;
  }
  // Only sync when execution is completely idle (not waiting on background tasks) and not an automated/subagent run.
  if (input.fullyIdle === false || isAutomatedSession(input) || isAgySubagent(input)) {
    allow();
    return;
  }
  const id = typeof input.conversationId === 'string' ? input.conversationId : '';
  const file = fullTranscriptPath(input);
  if (!id || !file) {
    allow();
    return;
  }
  try {
    const { name, dir } = resolveProfile(explicitProfile);
    const roots = appRootsFromInput(input);
    const project = (Array.isArray(input.workspacePaths) && typeof input.workspacePaths[0] === 'string' ? input.workspacePaths[0] : '') || (typeof input.cwd === 'string' ? input.cwd : '');
    const title = readAgyTitle(roots, id) || (typeof input.lastUserInput === 'string' ? input.lastUserInput.replace(/\s+/g, ' ').trim().slice(0, 110) : id);
    enqueueConversation(dir, { id, file, project, title, queuedAt: new Date().toISOString() });
    const child = spawn(process.execPath, ['--no-warnings', SELF_PATH, 'sync', '--profile', name, '--delay-ms', '300'], {
      detached: true,
      stdio: 'ignore',
      env: { ...process.env },
    });
    child.unref();
  } catch {
    // Never block Antigravity Stop on hook error.
  }
  allow();
}

async function runSync(explicitProfile, opts) {
  const { name, dir } = resolveProfile(explicitProfile);
  const releaseSync = acquireSyncLock(dir);
  if (!releaseSync) {
    if (!opts['delay-ms']) console.log('Another optchat-mem sync worker is already running.');
    return;
  }
  try {
    const delayMs = Number(opts['delay-ms'] ?? 0);
    if (delayMs > 0) await new Promise(r => setTimeout(r, delayMs));

    const [
      { createAgentSessionServices, ModelRegistry },
      { createCompressor },
      { UsageLedger },
      { checkpoint },
    ] = await Promise.all([
      optchatMod('node_modules/@earendil-works/pi-coding-agent/dist/index.js'),
      optchatMod('src/compactor.ts'),
      optchatMod('src/usage.ts'),
      optchatMod('src/checkpoint.ts'),
    ]);

    for (let pass = 0; pass < 4; pass++) {
      const snapshot = readQueue(dir);
      if (!snapshot.length) break;

      let unlock;
      try {
        unlock = await holdProfile(storeFor(dir), dir, name, describeOwner({ profile: name, pid: process.pid, host: hostname(), cwd: process.cwd() }), w => logSync(dir, `lock warn: ${w}`));
      } catch (err) {
        if (err instanceof ProfileBusyError) {
          logSync(dir, `deferred (${snapshot.length} queued): ${err.message}`);
          if (!opts['delay-ms']) console.log(`Deferred (${snapshot.length} queued): ${err.message}`);
          return;
        }
        throw err;
      }

      let mem;
      try {
        const config = loadConfig(dir);
        const services = await createAgentSessionServices({ cwd: optchatRoot });
        const registry = new ModelRegistry(services.modelRuntime);
        const usage = new UsageLedger(dir);
        const compress = createCompressor(registry, () => config.compactor, {
          onUsage: message => usage.compression(message, 'chat', 'agy-sync'),
          accepted: () => config.summaryAcceptBytes,
        });
        mem = await Memory.open(memoryDirectory(dir), compress, { warn: w => logSync(dir, `mem: ${w}`), jobs: config.jobs });

        const existingEntries = mem.entries();
        const existingConvIds = new Set(existingEntries.filter(e => e.origin?.source === 'agy').map(e => e.origin.conversation));
        const toAppend = [];

        for (const item of snapshot) {
          if (!existsSync(item.file)) continue;
          const info = statSync(item.file);
          const conv = {
            source: 'agy',
            id: item.id,
            file: item.file,
            title: item.title || item.id,
            project: item.project || '',
            date: item.queuedAt || info.mtime.toISOString(),
            size: info.size,
          };
          const parsed = await readConversation(conv);
          const { added } = deduplicate(existingEntries.concat(toAppend), parsed.entries);
          if (!added.length) continue;
          const batch = existingConvIds.has(item.id) ? added : withNotes(added);
          existingConvIds.add(item.id);
          toAppend.push(...batch);
        }

        if (toAppend.length) {
          for (const e of toAppend) mem.append(e.kind, e.text, e.date, e.receipt, e.origin);
          await mem.settle(AbortSignal.timeout(180_000), 'tree');
          await mem.close();
          mem = undefined;
          await checkpoint(dir);
          logSync(dir, `synced ${toAppend.length} entries from ${snapshot.length} conversation(s); total=${existingEntries.length + toAppend.length}`);
          if (!opts['delay-ms']) console.log(`Synced ${toAppend.length} entries from ${snapshot.length} conversation(s).`);
        } else {
          await mem.close();
          mem = undefined;
          logSync(dir, `checked ${snapshot.length} conversation(s): 0 new entries`);
          if (!opts['delay-ms']) console.log(`Checked ${snapshot.length} conversation(s): 0 new entries.`);
        }

        // Remove items we processed unless they were re-queued with a newer timestamp while we were syncing.
        const handled = new Map(snapshot.map(x => [x.id, x.queuedAt]));
        const remaining = readQueue(dir).filter(x => !handled.has(x.id) || x.queuedAt !== handled.get(x.id));
        writeQueue(dir, remaining);
      } finally {
        if (mem) await mem.close().catch(() => {});
        await unlock();
      }
    }
  } catch (err) {
    logSync(dir, `error: ${err instanceof Error ? err.message : String(err)}`);
    if (!opts['delay-ms']) throw err;
  } finally {
    releaseSync();
  }
}

const { pos, opts } = parseArgs(process.argv.slice(2));
const cmd = pos[0];

if (cmd === 'hook') {
  await runSessionStartHook(opts.profile, opts);
} else if (cmd === 'stop-hook') {
  runStopHook(opts.profile);
} else if (cmd === 'sync') {
  await runSync(opts.profile, opts);
} else if (cmd === 'view') {
  const { dir } = resolveProfile(opts.profile);
  const mem = await readMemory(memoryDirectory(dir));
  const maxBytes = opts['max-kb'] !== undefined ? resolveViewMaxBytes(opts) : Infinity;
  const { view } = renderWithLiveTail(mem, 0, maxBytes);
  process.stdout.write(view + '\n');
} else if (cmd === 'status') {
  const { name, dir } = resolveProfile(opts.profile);
  const memDir = memoryDirectory(dir);
  const mem = await readMemory(memDir);
  const entries = mem.entries();
  const view = mem.render();
  const maxBytes = resolveViewMaxBytes(opts);
  const folded = renderWithLiveTail(mem, 0, maxBytes);
  const queue = readQueue(dir);
  console.log(JSON.stringify({
    profile: name,
    memoryDir: memDir,
    entries: entries.length,
    latestDate: entries.at(-1)?.date ?? null,
    viewBytes: Buffer.byteLength(view),
    viewLines: view.split('\n').length,
    injectedMaxBytes: Number.isFinite(maxBytes) ? maxBytes : null,
    injectedBytes: Buffer.byteLength(folded.view),
    injectedLines: folded.view.split('\n').length,
    queuedSync: queue.length,
  }, null, 2));
} else if (cmd === 'zoom') {
  const target = pos[1];
  if (!target) {
    console.error('Usage: optchat-mem zoom <id|run-id> [n=1] [--offset N] [--limit N] [--profile P]');
    process.exit(2);
  }
  const { dir } = resolveProfile(opts.profile);
  const mem = await readMemory(memoryDirectory(dir));
  const offset = opts.offset !== undefined ? Number(opts.offset) : undefined;
  const limit = opts.limit !== undefined ? Number(opts.limit) : undefined;
  if (!/^\d+$/.test(target) || target.length === 8) {
    try {
      const saved = readRun(dir, target);
      if (saved.sessionFile) {
        const text = runTranscript(runMessages(saved));
        console.log(runPage(text, offset, limit));
        process.exit(0);
      }
    } catch {
      if (!/^\d+$/.test(target)) {
        console.error(`No run ${target}.`);
        process.exit(1);
      }
    }
  }
  const n = pos[2] !== undefined ? Number(pos[2]) : 1;
  console.log(mem.zoom(Number(target), n, offset, limit));
} else if (cmd === 'search') {
  const query = pos.slice(1).join(' ');
  if (!query) {
    console.error('Usage: optchat-mem search <query> [--before id] [--profile P]');
    process.exit(2);
  }
  const { dir } = resolveProfile(opts.profile);
  const mem = await readMemory(memoryDirectory(dir));
  const before = opts.before !== undefined ? Number(opts.before) : undefined;
  console.log(searchPage(mem, query, before));
} else if (cmd === 'date') {
  const id = pos[1];
  if (!id || !/^\d+$/.test(id)) {
    console.error('Usage: optchat-mem date <id> [--profile P]');
    process.exit(2);
  }
  const { dir } = resolveProfile(opts.profile);
  const mem = await readMemory(memoryDirectory(dir));
  console.log(mem.date(Number(id)));
} else {
  console.error([
    'Usage: optchat-mem <command> [args] [--profile <name>]',
    'Commands:',
    '  status                           Show active OptChat profile, entry count, and queued syncs',
    '  view                             Print the rendered OptChat memory tree',
    '  zoom <id|run-id> [n=1]           Expand summary line id+n or read full message/run',
    '  search <query> [--before id]     Search original messages, newest first',
    '  date <id>                        Show timestamp of message id',
    '  sync                             Drain any queued agy turns into OptChat memory now',
    '  hook                             Antigravity SessionStart hook (reads JSON from stdin)',
    '  stop-hook                        Antigravity Stop hook (enqueues turn and spawns background sync)',
    '  statusline [--threshold-k 150]   Fast Antigravity CLI statusLine rotate cue (reads JSON from stdin)',
  ].join('\n'));
  process.exit(cmd ? 2 : 0);
}
