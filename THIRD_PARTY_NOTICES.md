# Third-Party Notices and License Scope

Original code, scripts, and skills in this repository are licensed under the [MIT License](LICENSE) (`Copyright (c) 2026 jsongalvez`).

This repository also includes:
1. **CC BY 4.0 adaptations** inside `own/`, `hooks/`, `tools/`, and `install.sh`. Under CC BY 4.0 Section 2(a)(5)(B), original additions in this repository are licensed under MIT while the adapted upstream material remains subject to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution and change-indication terms.
2. **Vendored third-party skill packs** under `vendor/`, each retaining its own upstream license and copyright notices.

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

## Adapted Material (MIT)

Source: [warpdotdev/common-skills](https://github.com/warpdotdev/common-skills) — **MIT License**, Copyright (c) 2026 Denver Technologies, Inc.

| Local path | Upstream component | Changes made |
|---|---|---|
| [tools/conflict-context/extract_conflict_context.py](tools/conflict-context/extract_conflict_context.py) | [extract_conflict_context.py](https://github.com/warpdotdev/common-skills/blob/main/.agents/skills/resolve-merge-conflicts/scripts/extract_conflict_context.py) | Preserved explicit empty diff3 base/index-stage states, normalized POSIX relative paths, and added unit + live-git integration tests |

## Vendored Skill Packs (`vendor/`)

Each vendored directory carries its own `UPSTREAM` pin, `VENDOR.md`, and unmodified upstream license/notice files:

| Directory | Upstream | License | Upstream license & notice files |
|---|---|---|---|
| `vendor/pstack/` | [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude) (port of Cursor `pstack` / `cursor-team-kit` / `thermos`) | MIT | [LICENSE](vendor/pstack/LICENSE), [LICENSE-cursor-team-kit](vendor/pstack/LICENSE-cursor-team-kit), [LICENSE-thermos](vendor/pstack/LICENSE-thermos), [NOTICE.md](vendor/pstack/NOTICE.md), [NOTICE-skills.md](vendor/pstack/NOTICE-skills.md) |
| `vendor/mattpocock/` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | [LICENSE](vendor/mattpocock/LICENSE) |
| `vendor/hyperframes/` | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 | [LICENSE](vendor/hyperframes/LICENSE) |
| `vendor/inference-optimisation/` | [sybil-solutions/inference-optimisation-skill](https://github.com/sybil-solutions/inference-optimisation-skill) | MIT | [LICENSE](vendor/inference-optimisation/LICENSE) |
| `vendor/rea/` | [morluto/rea](https://github.com/morluto/rea) | MIT | [LICENSE](vendor/rea/LICENSE) |
| `vendor/dannymac180/` | [DannyMac180/skills](https://github.com/DannyMac180/skills) | MIT | [LICENSE](vendor/dannymac180/LICENSE) |
