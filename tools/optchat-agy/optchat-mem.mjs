import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { homedir } from 'node:os';
import { DatabaseSync } from 'node:sqlite';
import { pathToFileURL } from 'node:url';

const optchatRoot = resolve(process.env.OPTCHAT_REPO ?? join(homedir(), 'Work/pi-optchat'));
const optchatMod = rel => import(pathToFileURL(join(optchatRoot, rel)).href);
const [
  { readMemory },
  { lastProfile, memoryDirectory, profilePath },
  { searchPage, runPage },
  { readRun, runMessages },
  { runTranscript },
] = await Promise.all([
  optchatMod('src/memory.ts'),
  optchatMod('src/profiles.ts'),
  optchatMod('src/core/tools.ts'),
  optchatMod('src/runs.ts'),
  optchatMod('src/transcript.ts'),
]);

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

/** Check conversations/<id>.db field 5 (parent conversation id, set only on subagents). */
function isAgySubagent(input) {
  const id = typeof input.conversationId === 'string' ? input.conversationId : '';
  if (!id) return false;
  const roots = new Set();
  if (typeof input.transcriptPath === 'string' && input.transcriptPath) {
    // <appDataDir>/brain/<id>/.system_generated/logs/transcript.jsonl -> <appDataDir>
    const m = /^(.*?)[/\\]brain[/\\]/.exec(input.transcriptPath);
    if (m) roots.add(m[1]);
  }
  if (typeof input.artifactDirectoryPath === 'string' && input.artifactDirectoryPath) {
    const m = /^(.*?)[/\\]brain[/\\]/.exec(input.artifactDirectoryPath);
    if (m) roots.add(m[1]);
  }
  roots.add(join(homedir(), '.gemini/antigravity-cli'));

  for (const root of roots) {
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
      // Fail open: unreadable db does not block startup.
    } finally {
      db?.close();
    }
  }
  return false;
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

async function runHook(explicitProfile) {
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
    const mem = await readMemory(memoryDirectory(dir));
    const view = mem.render();
    const entries = mem.entries();
    const last = entries.at(-1);
    const header = [
      `[OptChat read-only memory snapshot · profile: ${name} · ${entries.length} entries · latest: ${last?.date ?? 'empty'}]`,
      'This is your shared OptChat summary tree (newest lines at the bottom). It is read-only here; nothing in this chat writes back until imported via Pi.',
      'To inspect details behind any line `id+n|...` or search original messages, run via shell:',
      `  optchat-mem zoom <id> [n]      # expand id+n into its two children, or n=1 for the full original message`,
      `  optchat-mem zoom <run-id>      # read a Pi subagent transcript by 8-char id`,
      `  optchat-mem search "<query>"   # search all original messages, newest first`,
      `  optchat-mem date <id>          # timestamp of message id`,
      '',
    ].join('\n');
    // Antigravity truncates any single injected systemMessage around ~48 KB (measured).
    // Split on newline boundaries into <= 42 KB steps so the entire bounded OptChat view arrives intact.
    const MAX_STEP_BYTES = 42_000;
    const chunks = [];
    let cur = header;
    for (const line of view.split('\n')) {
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

const { pos, opts } = parseArgs(process.argv.slice(2));
const cmd = pos[0];

if (cmd === 'hook') {
  await runHook(opts.profile);
} else if (cmd === 'view') {
  const { dir } = resolveProfile(opts.profile);
  const mem = await readMemory(memoryDirectory(dir));
  process.stdout.write(mem.render() + '\n');
} else if (cmd === 'status') {
  const { name, dir } = resolveProfile(opts.profile);
  const memDir = memoryDirectory(dir);
  const mem = await readMemory(memDir);
  const entries = mem.entries();
  const view = mem.render();
  console.log(JSON.stringify({
    profile: name,
    memoryDir: memDir,
    entries: entries.length,
    latestDate: entries.at(-1)?.date ?? null,
    viewBytes: Buffer.byteLength(view),
    viewLines: view.split('\n').length,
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
    // Try Pi subagent run transcript first if 8-char or non-numeric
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
    '  status                           Show active OptChat profile and entry count',
    '  view                             Print the rendered OptChat memory tree',
    '  zoom <id|run-id> [n=1]           Expand summary line id+n or read full message/run',
    '  search <query> [--before id]     Search original messages, newest first',
    '  date <id>                        Show timestamp of message id',
    '  hook                             Antigravity SessionStart hook (reads JSON from stdin)',
  ].join('\n'));
  process.exit(cmd ? 2 : 0);
}
