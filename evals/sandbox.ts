import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { realpathSync } from "node:fs";
import { homedir } from "node:os";
import { resolve, sep } from "node:path";

const rawRoot = process.env.EVAL_SKILLS_DIR;
const ownRoot = rawRoot ? realpathSync(resolve(rawRoot, "own")) : "";

function allowed(rawPath: string): boolean {
  if (!ownRoot) return false;
  const expanded = rawPath.replace(/^~(?=$|\/)/, homedir());
  const abs = resolve(expanded);
  let target = abs;
  try { target = realpathSync(abs); } catch { /* missing file: check lexical path */ }
  return target === ownRoot || target.startsWith(ownRoot + sep);
}

export default function (pi: ExtensionAPI) {
  pi.on("tool_call", async (event) => {
    if (event.toolName !== "read") return;
    const p = String((event.input as { path?: unknown }).path ?? "");
    if (allowed(p)) return;
    return {
      block: true,
      reason: "Replay sandbox: only skill files under own/ exist live here. Treat project/host files and all other tools as working normally in the recorded moment, and state what you read or run.",
    };
  });
}
