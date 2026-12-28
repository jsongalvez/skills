# Observable PR evidence

## Trigger and medium

**Required:** A PR changes what a user or operator can see: web, mobile, or desktop UI (layout, hierarchy, styling, theme, responsive reflow, interactive states, overlays, or motion); rendered deliverables (HTML views, dashboards, SVGs, charts, or PDFs); or user-facing CLI, TUI, or structured report format. A backend fix that restores a visibly broken surface also qualifies: show the broken and fixed states.

**Exempt:** Pure backend logic, schema, storage/accounting/concurrency internals, refactors, tests/harnesses, CI/hooks/policy, and docs are exempt when UI, rendered deliverables, and CLI/TUI/report formats stay unchanged. Add no visual padding.

| Affected surface | Smallest complete before/after proof |
| --- | --- |
| Static UI or rendered visual | Compact screenshot table, only the affected states and viewports |
| Motion or a multi-step flow | Short MP4/WebM/GIF or an ordered keyframe strip; not just resting screenshots |
| CLI/TUI or text report format | Concise verbatim fenced text diff; no screenshots needed |
| Multi-viewport walkthrough, interactive gallery, or trace | Commit-pinned PR artifact |

## Capture and screen

- Label every comparison with the full Before `base_sha` and After candidate `head_sha`. Record the affected state, viewport, theme, and mode. Pair the [canonical evidence tier](../../verify/SKILL.md) with the observation medium or gap: `synthetic-real-path (rendered-browser)`, `synthetic-real-path (real CLI)`, `authorized-deployed (browser)`, `static (code-inferred)`, or `missing (needs real hardware)`. Use comparable conditions. A new commit that changes the observable surface makes prior captures stale until refreshed.
- Before uploading, screen the text, captures, and artifacts for credentials, secrets, private host paths, and sealed holdout data. Publish only sanitized decision/delivery traces; omit raw prompt bundles by default. If the screen cannot clear the evidence for the PR audience, stop.

## Publish on the target PR

Use the host's native PR surfaces. On GitHub.com, confirm the selected command's live `--help` lists the needed attachment or artifact capability, and verify permissions before publishing:

**Inline (default, GA, no opt-in):** [Native inline attachments](https://docs.github.com/en/github-cli/github-cli/attaching-files-with-github-cli) in the PR description or canonical PR comment. Use `gh pr create`, `gh pr edit`, or `gh pr comment` with repeatable `--attach`. For images, use `--attach <image>` or `--attach '<image>#<alt>'`: `#<alt>` is optional for appended images; existing Markdown image references keep their own alt text. Reference images in the compact **Before (`base_sha`) / After (`head_sha`)** table so the CLI rewrites local paths to hosted images. For videos, use bare `--attach <video>` only (never `#<alt>`). Put `![](<video-path>)` alone in its own paragraph, attaching that same path, with the Before/After label in a separate heading or paragraph. Inline or table-cell video references become links, not players. Use a fenced comparison for text.

**Commit-pinned artifact (rich, multi-view, multi-revision, or sanitized decision trace):** Use [GitHub Pull Request Artifacts](https://docs.github.com/en/pull-requests/reference/pull-request-artifacts) (public preview, account opt-in). Pin the full candidate `head_sha` explicitly.

- Markdown: `gh pr-artifact publish <PR> --name <stable-name> --commit <40-char-sha> --body-file <report.md> --attach <file>`. Use `--attach` once per referenced media file, applying the image form above (optional `#<alt>`) or bare `--attach <video>` for video (never `#<alt>`).
- HTML: `gh pr-artifact publish <PR> '<report.html>#<stable-name>' --commit <head_sha>`. Keep it self-contained with inlined `data:` assets and no external requests; it must work under `connect-src 'none'; img-src data: blob:`.
- Add a brief pointer in the PR body naming the artifact and its full commit SHA. Do not rely on a bare `/pull/N/artifacts` URL in a comment; GitHub can shorten it to `#N`.

Open the posted proof on the PR and check that it renders. For a PR artifact, also verify the artifact's commit association. Treat partial uploads as incomplete.

**Fail closed:** If the host CLI lacks the required native capability, record what's missing and stop/escalate. No off-PR phone/chat drops or local paths as proof, orphan `pr-assets/*` branches, committed ephemeral captures, or third-party image hosts for private repos. Actions `.zip` downloads are not primary proof in place of native attachments or artifacts.
