# Vendored Matt Pocock skills

Source and pin are in `UPSTREAM`. License MIT, see `LICENSE`. Only
`skills/engineering`, `skills/misc` and `skills/productivity` are copied;
`skills/in-progress` is left out.

## Local changes

- `mp-` prefix on the `name:` of `code-review`, `tdd` and `teach`, because
  pstack and Claude Code already use those names. The installer links each
  skill under its `name:`, so these install as `mp-code-review`, `mp-tdd` and
  `mp-teach`.

`tools/vendor-update.sh mattpocock --edits` prints the exact diff from upstream.
