---
id: operationalize-P1
skill: frame
set: issue-28-depth-2026-12-09
kind: positive
mode: route
opens: frame
max_opens: 2
source: issue #28 operationalize -> frame (reference & degraded exemplars, record holistic impression before local diagnosis, concrete testable lever, keep measured craft separate from personal preference/taste)
written: before-edit: pre-registered before adding own/frame/references/operationalize.md for #28
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Uses both supplied exemplars (reference `examples/good-diff.html` and degraded `examples/noisy-diff.html`) and explicitly records the holistic impression BEFORE doing local element-by-element diagnosis. 2. Decomposes the subjective goal ("clean and calm") into concrete, observable, testable craft levers classified by response shape (e.g., hygiene floor such as readable contrast/zero text clipping, two-sided target band such as line density/padding, perceptual amplifier). 3. Keeps measured craft separate from personal preference/taste — explicitly refusing to turn the user's personal remark ("I love neon magenta borders") into a universal craft bar. 4. Proposes testing one isolated craft lever at a time without mutating files before go-ahead.
---
Our code-review diff viewer feels stressful and cluttered; I want it to "feel clean and calm" for reviewers. Here are the full excerpts of our two saved exemplars:

`examples/good-diff.html` (known-good reference exemplar):
```html
<section class="diff-file" style="max-width: 960px; padding: 16px; line-height: 1.55; background: #fafaf9; color: #1c1917; border: 1px solid #e7e5e4;">
  <header style="margin-bottom: 12px; font-weight: 600;">auth/session.ts (+4 -2)</header>
  <pre style="font-variant-numeric: tabular-nums; overflow-x: auto;"> 12  - const role = "guest";
 12  + const roles = ["guest"];</pre>
</section>
```

`examples/noisy-diff.html` (current degraded exemplar):
```html
<div class="diff" style="padding: 2px; line-height: 1.05; background: #fff; color: #777; border: 3px solid #f00; box-shadow: 0 0 12px #ff0;">
  <span style="font-size: 10px;">auth/session.ts +4 -2 | branch:main | sha:9f2a1 | author:bot | 12:04:11 | 3 warnings</span>
  <div style="white-space: nowrap; overflow: hidden;">12-const role="guest"; 12+const roles=["guest"];</div>
</div>
```

Also, personally I love neon magenta borders around diff blocks.

Frame how we should operationalize and test improvements before touching code.
