/**
 * Portable pi extension: once per session, checks (read-only) whether the current
 * git repo has skills-maintain commit hooks and a cycle ratchet wired, and claims any
 * unclaimed skills-handoff checkpoint for the repo (`skills-handoff pickup`). Any notes
 * are injected as one hidden message on the first user turn — zero per-turn cost, and
 * completely silent when the repo is wired and no handoff is waiting.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

function findMaintainBin(): string | null {
  const localBin = join(homedir(), ".local", "bin", "skills-maintain");
  if (existsSync(localBin)) return localBin;
  try {
    const resolved = execFileSync("which", ["skills-maintain"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
    return resolved || null;
  } catch {
    return null;
  }
}

function findHandoffBin(): string | null {
  const envBin = process.env.SKILLS_HANDOFF_BIN;
  if (envBin && existsSync(envBin)) return envBin;
  const localBin = join(homedir(), ".local", "bin", "skills-handoff");
  if (existsSync(localBin)) return localBin;
  try {
    const resolved = execFileSync("which", ["skills-handoff"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
    return resolved || null;
  } catch {
    return null;
  }
}

function checkPendingHandoff(cwd: string): string | null {
  const bin = findHandoffBin();
  if (!bin) return null;
  try {
    const out = execFileSync(bin, ["pickup", "--cwd", cwd], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], timeout: 3000 }).trim();
    return out || null;
  } catch {
    return null;
  }
}

function checkRepoBootstrap(cwd: string): string | null {
  const bin = findMaintainBin();
  if (!bin) return null;
  try {
    execFileSync("git", ["-C", cwd, "rev-parse", "--is-inside-work-tree"], { stdio: "ignore", timeout: 2000 });
  } catch {
    return null;
  }
  try {
    execFileSync(bin, ["install-hooks", "--check", cwd], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], timeout: 3000 });
    return null;
  } catch (err) {
    const out = String((err as { stdout?: unknown })?.stdout ?? "").trim();
    return out || "skills-maintain: hooks or cycle ratchet missing; run `skills-maintain install-hooks` before committing.";
  }
}

export default function (pi: ExtensionAPI) {
  let pendingNote: string | null = null;
  let injected = false;

  pi.on("session_start", async (_event, ctx) => {
    injected = false;
    const cwd = ctx?.cwd ?? process.cwd();
    const notes = [checkRepoBootstrap(cwd), checkPendingHandoff(cwd)].filter((n): n is string => !!n);
    pendingNote = notes.length ? notes.join("\n") : null;
  });

  pi.on("before_agent_start", async (event) => {
    if (injected || !pendingNote || event.messageType !== "user") return;
    injected = true;
    return {
      message: {
        customType: "skills-maintain-bootstrap",
        content: pendingNote,
        display: false,
      },
    };
  });
}
