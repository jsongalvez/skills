import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { homedir } from 'node:os';

function parseArgs(argv) {
  const opts = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const eq = a.indexOf('=');
    if (eq >= 0) opts[a.slice(2, eq)] = a.slice(eq + 1);
    else if (i + 1 < argv.length && !argv[i + 1].startsWith('--')) opts[a.slice(2)] = argv[++i];
    else opts[a.slice(2)] = 'true';
  }
  return opts;
}

function isQueuedInOptChat(convId, explicitProfile) {
  if (!convId) return false;
  try {
    const root = process.env.OPTCHAT_HOME || join(homedir(), '.optchat');
    let profile = explicitProfile || process.env.OPTCHAT_PROFILE || '';
    if (!profile) {
      const lp = join(root, 'last-profile');
      if (existsSync(lp)) profile = readFileSync(lp, 'utf8').trim();
    }
    if (!profile) return false;
    const qf = join(root, 'profiles', profile, 'runs', 'agy-sync', 'queue.json');
    if (!existsSync(qf)) return false;
    const items = JSON.parse(readFileSync(qf, 'utf8'));
    return Array.isArray(items) && items.some(x => x && x.id === convId);
  } catch {
    return false;
  }
}

try {
  const opts = parseArgs(process.argv.slice(2));
  const rawThreshold = opts['threshold-k'] ?? process.env.OPTCHAT_ROTATE_K ?? '150';
  const thresholdK = Number(rawThreshold);
  const thresholdTokens = (Number.isFinite(thresholdK) && thresholdK > 0 ? thresholdK : 150) * 1000;

  const raw = readFileSync(0, 'utf8').trim();
  if (!raw) process.exit(0);
  const data = JSON.parse(raw);

  const u = data?.context_window?.current_usage;
  let ctxTokens = 0;
  if (u && typeof u === 'object') {
    ctxTokens =
      (Number(u.input_tokens) || 0) +
      (Number(u.cache_read_input_tokens) || 0) +
      (Number(u.cache_creation_input_tokens) || 0);
  } else if (data?.exceeds_200k_tokens === true) {
    ctxTokens = 200_000;
  }

  if (ctxTokens < thresholdTokens) process.exit(0);

  if (data.agent_state && data.agent_state !== 'idle') process.exit(0);
  if ((Number(data.task_count) || 0) > 0) process.exit(0);
  if ((Number(data.pending_input_count) || 0) > 0) process.exit(0);
  if (data.tool_confirmation_pending === true) process.exit(0);
  if (Array.isArray(data.subagents) && data.subagents.some(s => s && s.status === 'running')) {
    process.exit(0);
  }

  const convId = data.conversation_id || data.session_id || '';
  const inQueue = isQueuedInOptChat(convId, opts.profile);
  const k = Math.round(ctxTokens / 1000);
  const full = `↻ ${k}k ctx · idle · ${inQueue ? 'OptChat syncing' : 'synced to OptChat'} — clean spot for a fresh chat`;
  const short = `↻ ${k}k ctx · ${inQueue ? 'syncing' : 'synced'} — fresh chat ok`;
  const width = Number(data.terminal_width) || 0;
  const line = width > 0 && width < full.length + 2 ? short : full;

  process.stdout.write(`\x1b[33m${line}\x1b[0m\n`);
} catch {
  // Never fail: agy disables statusLine after 30 consecutive non-zero exits.
}
