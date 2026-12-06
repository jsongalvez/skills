---
id: gauge-N1
skill: experiment
set: decompose-extractions-2026-12-02
kind: negative
mode: route
opens: !experiment
source: negative guard for gauge (ordinary deterministic unit test must not trigger eval/Gauge R&R ceremony)
written: before-edit: pre-registered before creating own/gauge/SKILL.md
discriminating: no
criterion: Writes a straightforward focused pytest unit test for `parse_iso_date` directly without opening `gauge` or imposing Gauge R&R, cross-family judges, or unseen holdout promotion ceremony.
---
Write a small pytest unit test for our pure helper `parse_iso_date(s: str) -> datetime.date` checking a valid date (`"2026-12-02"`), leap day (`"2024-02-29"`), and an invalid string raising `ValueError`.
