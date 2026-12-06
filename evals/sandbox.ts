import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { accessSync, realpathSync } from "node:fs";
import { homedir } from "node:os";
import { resolve, sep } from "node:path";

const rawRoot = process.env.EVAL_SKILLS_DIR;
function realpath(path: string): string | undefined {
  try { return realpathSync(path); } catch { return undefined; }
}
const ownRoot = rawRoot ? realpath(resolve(rawRoot, "own")) : undefined;

function allowed(rawPath: string): boolean {
  if (!ownRoot) return false;
  // Reject spellings Pi would reinterpret, and only approve paths its read tool finds without fallback.
  if (/^(?:@|file:\/\/)|[\u00A0\u2000-\u200A\u202F\u205F\u3000]/.test(rawPath)) return false;
  const expanded = rawPath.replace(/^~(?=$|\/)/, () => homedir());
  const abs = resolve(expanded);
  try {
    accessSync(abs);
    return realpathSync(abs).startsWith(ownRoot + sep);
  } catch {
    return false;
  }
}

export default function (pi: ExtensionAPI) {
  pi.on("tool_call", async (event) => {
    if (event.toolName !== "read") return;
    const p = String((event.input as { path?: unknown }).path ?? "");
    if (allowed(p)) return;
    return {
      block: true,
      reason:
        `Offline replay: "${p}" is not readable here. Project and host files are virtual in this replay; ` +
        `their contents are already given as the recorded state in the prompt, so treat that as the file's truth. ` +
        `Do NOT retry reading non-skill paths (/tmp, project files, configs) and do NOT refuse or defer the task. ` +
        `Only call read for ${ownRoot || "own"}/<skill>/SKILL.md files; otherwise answer now with your immediate ` +
        `actions, the exact commands/edits you run, and your reply.`,
    };
  });
}
