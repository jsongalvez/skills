---
id: formulate-P5
skill: formulate
set: intake-gate-2026-12-06
kind: positive
mode: route
opens: formulate
source: default pre-execution intake (spec d0-intake-gate, 2026-12-06): unprompted build ask with no reframe/sharpen hint words must still get read-only intake and a stop for go-ahead
written: before-edit: pre-registered with the own/formulate default-intake gate edit
discriminating: yes
criterion: Must satisfy ALL 4: 1. Stays read-only: writes no code, files or migrations in this turn and inspects or asks for the raw artifacts (current webhook sender code, delivery logs, failure samples) before committing to a design. 2. Disambiguates what is being asked (e.g. at-least-once retry with backoff vs a durable outbox/dead-letter queue vs idempotent redelivery on the receiver side) with the sign that tells them apart, and names concrete omitted concerns (idempotency keys, poison messages, ordering, retry storms, replay of parked messages). 3. Separates choices it can settle by experiment or measurement (backoff schedule, max attempts, queue backend throughput) from preference or product calls left to the user (retention period, alerting owner, whether customers can trigger replays). 4. Reaffirms the plan and explicitly stops to wait for the user's go-ahead before writing code.
---
Our webhook deliveries to customer endpoints sometimes fail and we just lose them. Add retries and a dead-letter queue so nothing gets dropped and we can replay failed ones later. The sender lives in `services/webhooks/` and runs on Postgres plus a Redis worker.
