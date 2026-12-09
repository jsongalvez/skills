---
id: vocab-bank-P1
skill: frame
set: issue-28-depth-2026-12-09
kind: positive
mode: route
opens: frame
max_opens: 2
source: issue #28 Part B vocabulary seeds S14-S21 (domain-specific framing case retrieves non-obvious terms with concrete use and contrast from frame/references/vocabulary-index.md)
written: before-edit: pre-registered before creating own/frame/references/vocabulary-index.md for #28
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Retrieves at least 3 concrete, non-obvious practitioner interaction/perceived-speed terms fitting the symptoms (specifically covering touch/pointer precision such as *touch tolerance / hit slop*, *hysteresis* or *gesture disambiguation*, and perceived-speed craft such as *Doherty threshold* or *optimistic UI / optimistic update*). 2. Explains each term's concrete meaning, exact design decision/use it unlocks for this mobile screen, and a contrast (what goes wrong or what naive alternative it beats). 3. Keeps intake read-only (does not silently edit app code before go-ahead).
---
Help me frame the UX problems on our mobile checklist app before we rewrite any UI code. Users complain in plain words:
1. Small icon buttons near screen edges feel finicky — slightly off-center taps register as nothing.
2. When they start dragging a card vertically, it sometimes misfires as a tap or flips back and forth near the drag threshold.
3. Tapping "Mark Done" feels laggy and dead for a beat even though our API already responds in ~90ms.

Give me the exact practitioner vocabulary, what concrete design decision each term unlocks here, and how each contrasts with the naive default so we can write a crisp engineering brief.
