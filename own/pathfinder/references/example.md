# Worked example (condensed)

A run of pathfinder on one complaint, step by step in one paragraph.

"I have no idea what my nightly data jobs actually do." Gate: (a) "can't see what happened" → a run report; (b) "nobody checks the output" → add checks; different actions, so pathfind. Goal (README): "fresh, correct tables by 7am". Shape (b) wins the independent check: the complaint cites an unnoticed bad load. Fields: data engineering's *write-audit-publish* (best fit, https://lakefs.io/blog/data-engineering-patterns-write-audit-publish/; breaks where a check lacks a threshold), manufacturing's *jidoka*, aviation's flight recorder. First principle: "bad data never reaches a published table" (passes the watcher test). Directions: an audit stage per job (go); a dashboard (dead: a better window); alerts alone (dead: still needs a watcher). The audit stage needs paid compute, so the design goes to the user.
