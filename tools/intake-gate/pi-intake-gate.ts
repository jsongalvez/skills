/**
 * pi-intake-gate: Pi adapter for intake_gate.py (the shared read-only intake state machine).
 *
 * Forwards input, before_agent_start (injecting the returned intake cue), tool_call, and
 * agent_end. Any subprocess error fails open so Pi never hangs on the gate.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { execFileSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const GATE_PY = join(dirname(fileURLToPath(import.meta.url)), "intake_gate.py");

function skipped(): boolean {
  return process.env.INTAKE_GATE_BYPASS === "1" || Boolean(process.env.WD_RUN_ID);
}

function sessionId(ctx: any): string {
  try {
    return String(ctx?.sessionManager?.getSessionId?.() ?? "unknown");
  } catch {
    return "unknown";
  }
}

function callGate(subcmd: string, payload: Record<string, unknown>): Record<string, any> {
  try {
    const out = execFileSync("python3", [GATE_PY, subcmd], {
      input: JSON.stringify(payload),
      encoding: "utf8",
      timeout: 3000,
    });
    const parsed = out.trim() ? JSON.parse(out) : {};
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

export default function (pi: ExtensionAPI) {
  let pendingCue: string | null = null;

  pi.on("input", (event: any, ctx: any) => {
    pendingCue = null;
    if (!skipped()) {
      const res = callGate("pi-input", { session_id: sessionId(ctx), prompt: event?.text ?? "" });
      if (typeof res.context === "string" && res.context.trim()) {
        pendingCue = res.context.trim();
      }
    }
    return { action: "continue" };
  });

  pi.on("before_agent_start", async (event: any) => {
    if (!pendingCue || event?.messageType !== "user") return;
    const content = pendingCue;
    pendingCue = null;
    return {
      message: {
        customType: "intake-gate-cue",
        content,
        display: false,
      },
    };
  });

  pi.on("tool_call", (event: any, ctx: any) => {
    if (skipped()) return undefined;
    const res = callGate("pi-tool", {
      session_id: sessionId(ctx),
      tool_name: event?.toolName,
      tool_input: event?.input ?? {},
    });
    if (res.block === true) return { block: true, reason: String(res.reason ?? "intake-gate hold") };
    return undefined;
  });

  pi.on("agent_end", (_event: any, ctx: any) => {
    pendingCue = null;
    if (!skipped()) callGate("pi-agent-end", { session_id: sessionId(ctx) });
  });
}
