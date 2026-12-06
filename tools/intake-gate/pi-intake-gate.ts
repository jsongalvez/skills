/**
 * pi-intake-gate: Pi adapter for intake_gate.py (the shared read-only intake state machine).
 *
 * Design: ~/Work/tries/formulate-intake-gate/design.md (Option 4). Every decision lives in
 * intake_gate.py; this file only forwards three events to it:
 *   input       -> `pi-input`      (classifies the new user turn)
 *   tool_call   -> `pi-tool`       (direct calls and calls nested under `codemode`; blocks only
 *                                   when the config says enforce and the session is held)
 *   agent_end   -> `pi-agent-end`  (an intake turn ended: wait for the go-ahead)
 * Any subprocess error passes the call through, so Pi never hangs on the gate.
 * Headless workers (INTAKE_GATE_BYPASS=1 or WD_RUN_ID set) skip the gate entirely.
 * Install: list this file under `extensions` in ~/.pi/agent/settings.json, then /reload.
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
  pi.on("input", (event: any, ctx: any) => {
    if (!skipped()) callGate("pi-input", { session_id: sessionId(ctx), prompt: event?.text ?? "" });
    return { action: "continue" };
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
    if (!skipped()) callGate("pi-agent-end", { session_id: sessionId(ctx) });
  });
}
