# Third-party notices

The original code, scripts, and skills in this repository are under the [MIT License](LICENSE), copyright (c) 2026 jsongalvez. Some parts adapt other people's work, listed here with their licenses. All of it has been rewritten or combined with other material; git history shows the changes.

## Adapted under CC BY 4.0

From [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills), copyright Slopware Engineer / `@aienginerd`, under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The adapted material stays under that license. Our additions are under MIT.

| File here | What it came from | What we changed |
|---|---|---|
| [own/verify/SKILL.md](own/verify/SKILL.md) | the `msw` kernel and the CODER Loop review kernel | Rewritten as the "if I leave this out" test and the rule for sorting review comments, next to our own rules on finding callers and proving changes |
| [own/principles/SKILL.md](own/principles/SKILL.md) | `msl` | Shortened to the plain-language handoff rules |
| [own/design/SKILL.md](own/design/SKILL.md) | the limit-authority idea in `msw` | Reduced to one rule: say where each limit comes from |
| [own/retrospective/SKILL.md](own/retrospective/SKILL.md) | the CODER Loop postmortem | Rewritten around session logs and the two-strike rule |
| [tools/derive/derive.py](tools/derive/derive.py) | the paired Claude and Codex plugin manifests | Reimplemented to generate both from the skills themselves |

## Adapted under Apache 2.0

From [facebookresearch/code-proof](https://github.com/facebookresearch/code-proof), under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). [own/verify/references/formal-models.md](own/verify/references/formal-models.md) and [own/verify/references/audit.md](own/verify/references/audit.md) restate its ideas in our own words: comparing a model with code by direction, checking that a proof covered something, and reproducing a bug in the untouched original.

From [pbakaus/impeccable](https://github.com/pbakaus/impeccable), under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). UI craft ideas are restated in clean-room prose in [own/ui-craft/SKILL.md](own/ui-craft/SKILL.md) and its references; no source scripts or passages are incorporated.

## Ideas from MIT-licensed projects

- [mattpocock/skills](https://github.com/mattpocock/skills): skill landing checks, separate review of requirements and structure, and staged design decisions, restated in clean-room prose in [own/distill/references/landing-check.md](own/distill/references/landing-check.md), [own/reviewer/SKILL.md](own/reviewer/SKILL.md) and [own/design/SKILL.md](own/design/SKILL.md).
- [liliMozi/pathfinder](https://github.com/liliMozi/pathfinder): naming the field, framing questions as a practitioner and explaining specialist terms plainly, restated in clean-room prose in [own/frame/SKILL.md](own/frame/SKILL.md) and [own/principles/SKILL.md](own/principles/SKILL.md). No guides are vendored.
- [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude): parts of [own/verify/SKILL.md](own/verify/SKILL.md), [own/explicit-states/SKILL.md](own/explicit-states/SKILL.md), and [own/design/SKILL.md](own/design/SKILL.md).
- [sybil-solutions/inference-optimisation-skill](https://github.com/sybil-solutions/inference-optimisation-skill): parts of [own/optimize/SKILL.md](own/optimize/SKILL.md).
- [emilkowalski/skills](https://github.com/emilkowalski/skills): interaction and motion ideas, restated in clean-room prose in [own/ui-craft/SKILL.md](own/ui-craft/SKILL.md) and its references.
- [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill): visual craft ideas, restated in clean-room prose in [own/ui-craft/SKILL.md](own/ui-craft/SKILL.md) and its references.
