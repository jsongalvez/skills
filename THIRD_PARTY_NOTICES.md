# Third-Party Notices and License Scope

Original code, scripts, and skills in this repository are licensed under the [MIT License](LICENSE) (`Copyright (c) 2026 jsongalvez`).

This repository also includes **CC BY 4.0 adaptations** inside `own/`, `hooks/`, `tools/`, and `install.sh`. Under CC BY 4.0 Section 2(a)(5)(B), original additions in this repository are licensed under MIT while the adapted upstream material remains subject to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution and change-indication terms.

## Adapted Material (CC BY 4.0)

Source: [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) — **Creative Commons Attribution 4.0 International ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))**, Copyright Slopware Engineer / `@aienginerd`.

Modified and integrated into this repository's phase-transition skill architecture and tooling (see git history and `Cuts:` trailers for provenance):

| Local path | Upstream component | Changes made |
|---|---|---|
| [own/verify/SKILL.md](own/verify/SKILL.md) | `msw` kernel & CODER Loop review kernel | Restructured and consolidated into this library's `verify` playbook alongside single-source and formal verification rules |
| [own/principles/SKILL.md](own/principles/SKILL.md), [tools/plain-guard/plain_guard.py](tools/plain-guard/plain_guard.py) | `msl` | Distilled into plain-report guidance in `principles` and deterministic egress/plain-guard sensors |
| [own/frame/SKILL.md](own/frame/SKILL.md) | `msw` (limit authority concept) | Integrated limit-authority audit line citing local owner/contract sources |
| [own/retrospective/SKILL.md](own/retrospective/SKILL.md) | CODER Loop postmortem | Added conservative model-routing calibration rule |
| [hooks/session-start/README.md](hooks/session-start/README.md), [tools/derive/derive.py](tools/derive/derive.py), [install.sh](install.sh) | `msw-hook` & dual Claude/Codex plugin manifests | Re-implemented for this repo's `principles` router and stdlib manifest derivation |

## Watched Upstream Skill Repositories (`upstreams.tsv`)

Local vendored copies under `vendor/` were retired in Phase 5; [upstreams.tsv](upstreams.tsv) pins upstream repositories for lightweight GitHub compare watching via [tools/vendor-watch/vendor_watch.py](tools/vendor-watch/vendor_watch.py) (prior snapshots remain in git history). Core agent-writing principles distilled from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT) are folded into [own/distill/SKILL.md](own/distill/SKILL.md).
