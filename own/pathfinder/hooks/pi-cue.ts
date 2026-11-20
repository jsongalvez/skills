/**
 * pi extension: before the lead answers each user message, add a hidden cue to open pathfinder.
 * Owner asked for it 2026-11-20 ("a hook to all my messages to turn on pathfinder").
 * Earlier reminder trials caught 1/8 vs 0/8 (tries/pathfinder-hook); each firing is logged to
 * ~/.local/state/pathfinder-cue.jsonl so the daily retrospective can count cue vs skill opened.
 */
import { appendFileSync, mkdirSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SKILL = resolve(dirname(fileURLToPath(import.meta.url)), "..", "SKILL.md");
const LOG = join(homedir(), ".local", "state", "pathfinder-cue.jsonl");
const CUE =
  `pathfinder: before replying to this message, read ${SKILL} and apply its gate: ` +
  `pathfind if it holds, else route by the principles list.`;

export default function (pi: any) {
  /** Only the session that owns spawn (the OptChat lead) talks to the owner; subagents skip. */
  const isLead = () => pi.getAllTools().some((tool: any) => tool.name === "spawn");

  pi.on("before_agent_start", () => {
    try {
      if (!isLead()) return undefined;
      try {
        mkdirSync(dirname(LOG), { recursive: true });
        appendFileSync(LOG, JSON.stringify({ at: new Date().toISOString(), outcome: "cue" }) + "\n");
      } catch { /* a refused log must not drop the cue */ }
      return { message: { customType: "pathfinder-cue", content: CUE, display: false } };
    } catch {
      return undefined;
    }
  });
}
