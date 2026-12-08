---
id: trace-tier-dedupe-P1
skill: optimize
set: seeds-2026-12-08
kind: positive
mode: route
opens: optimize,experiment
source: Epic #19 Wave 1 seeds S38 and S05/S27 (lossless trace dedupe plus tiered judging of long agent logs)
written: before-edit: pre-registered from 2026-12-08 49-seed epic
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Losslessly deduplicates the replayed history: stores each message once with ordered per-turn references so every original request can be reconstructed exactly, while keeping genuine repeated identical tool calls as separate events (order and count preserved). 2. Routes JSON schema/format validity to deterministic code (a parser or schema validator), not to any model. 3. Routes the narrow yes/no flags to a cheap classifier or small model that is first calibrated against a reference/labelled sample, with uncertain cases escalated. 4. Uses the frontier model only for the one cross-turn reasoning judgment, feeding it retrieved, cited slices of the trace rather than the raw 1.5M-token log or every turn.
---
Our eval pipeline grades multi-turn agent logs. Each log is about 1.5M tokens because every turn's request resends the full conversation history so far. Right now we send every single turn, with its full history, to our frontier model and ask it three kinds of questions:

1. Is the tool-call output valid JSON matching our schema?
2. Simple yes/no flags per turn (e.g. "did the agent apologise?", "did it call a tool?").
3. One judgment per log: "Did the agent's final plan correctly use what it learned in earlier turns?"

This is burning most of our monthly model budget. Some logs contain the agent calling the same tool with the same arguments several times in a row on purpose (retries), and those repeats matter for grading. Redesign the pipeline: what exactly do you change?
