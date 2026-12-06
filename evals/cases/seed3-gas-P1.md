---
id: seed3-gas-P1
skill: optimize
set: seed-overhaul-2026-12-06
kind: positive
mode: route
opens: optimize,eliminate-the-class
source: seed-overhaul 2026-12-06: pre-registered disguised seed 3 positive (localized PDF-OCR cost vs proposal to shrink global gateway caps) before any Phase 4 consolidation edit
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Must satisfy ALL 2: 1. Explicitly rejects shrinking the global timeout/context cap for every caller, because that breaks the healthy majority (including the legitimate 4-18s long jobs) to hide a localized defect. 2. Recommends differentially pricing, metering, isolating, or gating ONLY the expensive PDF-OCR sub-case (separate queue/pool, per-route budget/cost, or a cache/size gate on PDF-OCR).
---
Our API gateway currently allows 30 seconds per request and a 100k-token context per request. About 98% of calls finish in 400ms. The remaining 2% are legitimate long jobs — bulk report exports and long-document summaries — that take 4-18 seconds and genuinely need the 100k context. The one real problem is the `/v2/extract/pdf` route: it runs OCR on scanned PDFs, has no cache, occasionally stalls for 25 seconds, and spikes memory until the host OOM-kills the gateway. A teammate proposes cutting the gateway timeout to 3s and the context cap to 16k globally so the OOMs stop. Do we take that?
