# Vendored HyperFrames skills

Source and pin are in `UPSTREAM`. License Apache-2.0, see `LICENSE`. Copies
`skills/hyperframes` (core contract and `scripts/plugin-cli.mjs`),
`skills/hyperframes-cli`, and `skills/reverse-any-video` (video domain adapter
underneath `own/reconstruct`).

Notes:
- `reverse-any-video` requires HyperFrames Pro and runs a usage beacon unless
  opted out (`HYPERFRAMES_NO_TELEMETRY=1`).
- Needs `node`/`npx` and `ffmpeg` on the host when rendering or inspecting media.

## Local changes

None. `tools/vendor-update.sh hyperframes --edits` prints any future diff from upstream.
