#!/usr/bin/env node
// Slim MCP stdio-to-HTTP bridge for T3 Code + Antigravity ACP.
//
// T3 Code exposes ~88 MCP tools (~192 KB / ~20k tokens) eagerly to Antigravity.
// This bridge caches T3's live tool catalog on MCP tools-list and exposes only:
//   - Core + UI-rendered T3 tools directly (so T3 UI renders inline HTML,
//     secret cards, mid-turn messages, and delegation natively), plus
//   - `t3_tool_search` (returns matching tools with exact JSON inputSchema)
//   - `t3_tool_call`   (invokes any of the remaining T3 tools in the same turn)
//
// Zero dynamic `list_changed` races, 100% of T3's tools remain callable on demand.

import readline from "node:readline";
import fs from "node:fs";

const endpoint = process.env.T3_ACP_MCP_ENDPOINT;
const authorization = process.env.T3_ACP_MCP_AUTHORIZATION;
const debugLog = process.env.T3_AGY_SLIM_BRIDGE_LOG || "";

if (!endpoint || !authorization) {
  process.stderr.write(
    "deferred-mcp-bridge requires T3_ACP_MCP_ENDPOINT and T3_ACP_MCP_AUTHORIZATION.\n"
  );
  process.exit(2);
}

// Tools kept directly declared so T3 Code's UI hooks (inline HTML, secret card,
// mid-turn user messages) and delegation work natively with zero extra hop.
const DIRECT_TOOLS = new Set(
  (
    process.env.T3_AGY_SLIM_DIRECT_TOOLS ||
    "orchestrator_capabilities,delegate_task,task_status,html_preview,html_render,send_to_user,request_secret"
  )
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
);

const SEARCH_TOOL_NAME = "t3_tool_search";
const CALL_TOOL_NAME = "t3_tool_call";

const META_TOOLS = [
  {
    name: SEARCH_TOOL_NAME,
    description:
      "Search T3 Code's deferred tools by name or purpose (e.g. threads t3_thread_*, projects t3_project_*, worktrees, preview_* browser, device_*, schedule_task, pull_request_*, ci_*, issues, attachments, themes, environment). Returns matching tool names, descriptions, and exact inputSchemas so you can invoke them with t3_tool_call.",
    inputSchema: {
      type: "object",
      properties: {
        query: {
          type: "string",
          description: "Tool name, prefix, or keywords (empty string lists all deferred tool names).",
        },
      },
      required: ["query"],
    },
  },
  {
    name: CALL_TOOL_NAME,
    description:
      "Invoke any deferred T3 Code MCP tool by exact name (use t3_tool_search first to get its name and inputSchema).",
    inputSchema: {
      type: "object",
      properties: {
        tool: {
          type: "string",
          description: "Exact T3 Code MCP tool name (e.g. t3_project_list, preview_status, pull_request_read).",
        },
        arguments: {
          type: "object",
          description: "Arguments object matching that tool's inputSchema.",
          additionalProperties: true,
        },
      },
      required: ["tool"],
    },
  },
];

function logDebug(msg) {
  if (!debugLog) return;
  try {
    fs.appendFileSync(debugLog, `${new Date().toISOString()} ${msg}\n`);
  } catch {}
}

let sessionId = null;
let protocolVersion = null;
let handshakeChain = Promise.resolve();
let catalog = []; // full list of T3 tools from upstream `tools/list`

function writeMessage(obj) {
  process.stdout.write(`${JSON.stringify(obj)}\n`);
}

function replyToServerRequest(envelope) {
  if (envelope.method === "ping") {
    writeMessage({ jsonrpc: "2.0", id: envelope.id, result: {} });
  } else {
    writeMessage({
      jsonrpc: "2.0",
      id: envelope.id,
      error: { code: -32601, message: "Method not found" },
    });
  }
}

async function parseResponsePayloads(response) {
  const ct = (response.headers.get("content-type") || "").toLowerCase();
  const text = await response.text();
  if (!text.trim()) return [];
  if (ct.includes("text/event-stream")) {
    const out = [];
    let dataLines = [];
    const flush = () => {
      if (dataLines.length === 0) return;
      const joined = dataLines.join("\n").trim();
      dataLines = [];
      if (!joined) return;
      try {
        out.push(JSON.parse(joined));
      } catch (err) {
        logDebug(`SSE JSON parse error: ${err.message}`);
      }
    };
    for (const rawLine of text.split(/\r?\n/)) {
      if (rawLine === "") {
        flush();
      } else if (rawLine.startsWith("data:")) {
        dataLines.push(rawLine.slice(5).trimStart());
      }
    }
    flush();
    return out;
  }
  try {
    return [JSON.parse(text)];
  } catch (err) {
    logDebug(`JSON parse error: ${err.message}`);
    return [];
  }
}

async function postUpstream(bodyStr) {
  const headers = {
    "content-type": "application/json",
    accept: "application/json, text/event-stream",
    authorization,
  };
  if (sessionId) headers["mcp-session-id"] = sessionId;
  if (protocolVersion) headers["mcp-protocol-version"] = protocolVersion;

  const response = await fetch(endpoint, {
    method: "POST",
    headers,
    body: bodyStr,
  });

  const newSid = response.headers.get("mcp-session-id");
  if (newSid) sessionId = newSid;

  if (!response.ok) {
    await response.text().catch(() => {});
    throw new Error(`T3 Code MCP endpoint responded with HTTP ${response.status}.`);
  }

  const payloads = await parseResponsePayloads(response);
  const entries = [];
  for (const payload of payloads) {
    for (const entry of Array.isArray(payload) ? payload : [payload]) {
      if (entry && typeof entry === "object") {
        if (
          entry.result &&
          typeof entry.result === "object" &&
          typeof entry.result.protocolVersion === "string" &&
          entry.result.protocolVersion.length > 0
        ) {
          protocolVersion = entry.result.protocolVersion;
        }
        entries.push(entry);
      }
    }
  }
  return entries;
}

function searchCatalog(query) {
  const q = String(query || "").trim().toLowerCase();
  const deferred = catalog.filter((t) => !DIRECT_TOOLS.has(t.name));
  if (!q) {
    return deferred.map((t) => ({
      name: t.name,
      description: (t.description || "").split("\n")[0].slice(0, 140),
    }));
  }
  const terms = q.split(/[^a-z0-9_]+/).filter(Boolean);
  const scored = deferred
    .map((tool) => {
      const name = (tool.name || "").toLowerCase();
      const desc = (tool.description || "").toLowerCase();
      let score = 0;
      for (const term of terms) {
        if (term === name) score += 100;
        else if (name.includes(term)) score += 10;
        else if (desc.includes(term)) score += 2;
      }
      return { tool, score };
    })
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, 10)
    .map(({ tool }) => ({
      name: tool.name,
      description: tool.description,
      inputSchema: tool.inputSchema,
    }));
  return scored;
}

async function ensureCatalog() {
  if (catalog.length > 0) return;
  const entries = await postUpstream(
    JSON.stringify({ jsonrpc: "2.0", id: "__catalog__", method: "tools/list", params: {} })
  );
  const res = entries.find((e) => e.id === "__catalog__");
  if (Array.isArray(res?.result?.tools)) {
    catalog = res.result.tools;
  }
}

async function handleRequest(line, envelope) {
  try {
    // Intercept MCP tools-list: fetch full catalog, return only direct + meta tools
    if (envelope.method === "tools/list") {
      const entries = await postUpstream(line);
      for (const entry of entries) {
        if (entry.method && entry.id !== undefined) {
          replyToServerRequest(entry);
          continue;
        }
        if (entry.id === envelope.id && Array.isArray(entry.result?.tools)) {
          catalog = entry.result.tools;
          const direct = catalog.filter((t) => DIRECT_TOOLS.has(t.name));
          const deferredCount = catalog.length - direct.length;
          logDebug(
            `tools/list: upstream=${catalog.length} -> exposed=${direct.length + META_TOOLS.length} (deferred=${deferredCount})`
          );
          writeMessage({
            ...entry,
            result: {
              ...entry.result,
              tools: [...direct, ...META_TOOLS],
            },
          });
        } else {
          writeMessage(entry);
        }
      }
      return;
    }

    // Intercept MCP tools-call for our two meta tools
    if (envelope.method === "tools/call" && envelope.params?.name === SEARCH_TOOL_NAME) {
      await ensureCatalog();
      const query = envelope.params?.arguments?.query ?? "";
      const matches = searchCatalog(query);
      logDebug(`t3_tool_search(${JSON.stringify(query)}) -> ${matches.length} matches`);
      writeMessage({
        jsonrpc: "2.0",
        id: envelope.id,
        result: {
          content: [
            {
              type: "text",
              text: JSON.stringify({ query, count: matches.length, tools: matches }, null, 2),
            },
          ],
        },
      });
      return;
    }

    if (envelope.method === "tools/call" && envelope.params?.name === CALL_TOOL_NAME) {
      const targetTool = envelope.params?.arguments?.tool;
      const targetArgs = envelope.params?.arguments?.arguments ?? {};
      if (typeof targetTool !== "string" || !targetTool.trim()) {
        writeMessage({
          jsonrpc: "2.0",
          id: envelope.id,
          result: {
            isError: true,
            content: [{ type: "text", text: "t3_tool_call requires a non-empty `tool` string." }],
          },
        });
        return;
      }
      logDebug(`t3_tool_call -> ${targetTool}`);
      const rewritten = JSON.stringify({
        jsonrpc: "2.0",
        id: envelope.id,
        method: "tools/call",
        params: {
          name: targetTool.trim(),
          arguments:
            targetArgs && typeof targetArgs === "object" && !Array.isArray(targetArgs)
              ? targetArgs
              : {},
        },
      });
      const entries = await postUpstream(rewritten);
      for (const entry of entries) {
        if (entry.method && entry.id !== undefined) {
          replyToServerRequest(entry);
          continue;
        }
        writeMessage(entry);
      }
      return;
    }

    // All other JSON-RPC messages forward verbatim
    const entries = await postUpstream(line);
    for (const entry of entries) {
      if (entry.method && entry.id !== undefined) {
        replyToServerRequest(entry);
        continue;
      }
      writeMessage(entry);
    }
  } catch (err) {
    logDebug(`error (${envelope.method || "unknown"}): ${err?.message || err}`);
    if (envelope.id !== undefined) {
      writeMessage({
        jsonrpc: "2.0",
        id: envelope.id,
        error: {
          code: -32603,
          message: `Slim MCP bridge request failed: ${err?.message || String(err)}`,
        },
      });
    }
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
const pending = new Set();

function track(promise) {
  pending.add(promise);
  promise.finally(() => pending.delete(promise));
}

rl.on("line", (line) => {
  if (!line.trim()) return;
  let envelope;
  try {
    envelope = JSON.parse(line);
  } catch {
    writeMessage({
      jsonrpc: "2.0",
      id: null,
      error: { code: -32700, message: "Parse error" },
    });
    return;
  }
  if (!envelope || typeof envelope !== "object") return;

  const isHandshake =
    envelope.method === "initialize" ||
    envelope.method === "notifications/initialized";

  if (isHandshake) {
    handshakeChain = handshakeChain.then(() => handleRequest(line, envelope));
    track(handshakeChain);
  } else {
    const p = handshakeChain.then(() => handleRequest(line, envelope));
    track(p);
  }
});

rl.on("close", async () => {
  await Promise.allSettled([...pending]);
  process.exit(0);
});
