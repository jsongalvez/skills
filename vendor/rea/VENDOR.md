# Vendored REA (`reverse-engineer-anything`)

Source and pin are in `UPSTREAM`. License see `LICENSE`. Only the user-facing
`.agents/skills/reverse-engineer-anything` skill (with its `references/`) is
copied; internal REA repo-maintenance skills (`rea-analysis-optimization`,
`rea-changelog-update`, `rea-ci-tests-audit`, `rea-tool-design`) are left out.

Software/binary/web domain adapter underneath `own/reconstruct`. Requires the
`rea` CLI / MCP server (`npx rea-agents@latest`) when actually invoked.

## Local changes

None. `tools/vendor-update.sh rea --edits` prints any future diff from upstream.
