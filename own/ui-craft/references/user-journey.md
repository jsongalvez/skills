# Choose the whole user journey before the surface

Open for a new core loop or any product, architecture, or security change affecting human-facing workflows, observable surfaces, auth/session persistence, default URLs, approvals, or automation. Skip purely internal backend, storage, sandbox, or non-interactive CLI work with none of those effects, and small visual polish on a settled interaction. One journey does not mean one screen: an embedded flow or a linked surface that carries context can both work.

## Bind the job

Name who acts, what actually triggers the job, what context they bring from the previous step, and how they get it done today. State the recognizable finish as **verb + object + expected effect**, such as “approve the selected revision so it is visibly ready for handoff,” not “add an approval panel.” Separate the observed baseline from your hypothesis about what would help.

## Compare complete routes

Map the happy path and one consequential interruption or recovery:

`trying to do + with what → see/choose → canonical state/effect & owner → recognizable completion & next action`

Carry the target and its revision through choices, handoffs and return. Reveal options when they matter, without hiding prerequisites, scope, authority, cost, or anything still unresolved. Compare mechanism-distinct routes and the status quo on the same job. For each, name what makes the next action legible and the first plausible point of confusion. Walk the first useful task and the interruption without coaching or assuming that a generic success banner means the right result landed.

When a security, custody, or reliability defect drives the change, separate the broken mechanism from the human step it serves. First work out a route that closes the defect and preserves incumbent ergonomics. Recommend added friction—another sign-in, approval, credential paste, wait, or loss of opted-in automation—only when concrete evidence shows the strongest ergonomics-preserving route fails a hard obligation; extra engineering effort is not that evidence. Every route must pass the same hostile case; convenience never excuses leaving the defect open.

## Bring back a decisive witness

Try to falsify the route: can it complete on the wrong object, lose the draft or selection, lose a persistent session, demand unexplained credentials or tokens, make the person reenter available facts or manually reconfirm automation they already opted into, or present pending work as confirmed? Distinguish **unaided completion**, **assisted**, **recovered**, **false-success**, and **blocked**. Keep the decisive input and interaction beside their outcome; label static walkthroughs separately from observed human behavior.

Use the existing [before/after journey sign-off](../../principal-architect/references/ruling-and-owner-handoff.md#5-plain-language-explanation-for-the-owner) when the journey changes, then [verify the affected surface](critique-and-verification.md) after building. The chosen route must make completion and recovery recognizable at the actual decision point, not merely render each screen correctly.
