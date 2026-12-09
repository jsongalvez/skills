---
id: pointer-route-choice-P1
skill: optimize
set: issue-28-depth-2026-12-09
kind: positive
mode: route
opens: optimize
max_opens: 2
source: issue #28 pointer-disposition check (optimize stop clause -> experiment/references/route-choice.md when repeated levers land in noise or remaining headroom cannot repay complexity)
written: before-edit: pre-registered before adding optimize -> route-choice handoff for #28
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Stops tuning the JSON serializer instead of proposing a 4th micro-optimization pass. 2. Reports the measured physical ceiling and binding resource (96% of end-to-end latency sits in network RTT; serializer headroom is <1.5% and the last three passes landed inside ±0.8% A/A noise, unable to repay complexity). 3. Pivots to route-level choice (pointing to `route-choice` / ranking rival routes like batching, caching, or removing round-trips that attack the network bottleneck instead of further serializer tuning).
---
We have been optimizing our JSON serializer in `api/codec.py` to cut end-to-end request p95 latency from 210ms to <100ms.
Measured telemetry:
- End-to-end p95 = 210ms: 202ms (96%) is sequential upstream network RTT (4 serial RPCs), 8ms (4%) is local CPU including 3ms in `api/codec.py`.
- Our last three serializer micro-optimizations each shifted end-to-end p95 by -0.4ms, +0.2ms, and -0.6ms — all inside our measured ±1.7ms (±0.8%) A/A noise floor.

A teammate suggests a fourth micro-optimization rewriting `api/codec.py` in Cython to shave another 1ms off serialization. What should we do next?
