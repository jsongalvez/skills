# Where to search, and how to follow a lead

Use whatever search tools and research models you have here, and more than one if you can. A single search engine has a single set of blind spots.

## Channels

| Kind | Where | How far to trust it |
|---|---|---|
| People doing the job | Working systems, command-line tools, reference implementations, issue trackers, release notes, migration write-ups, postmortems, package registries | Good for what really breaks. Check claims in the code. |
| Published work | Journals and conferences in neighboring fields, not only your own; textbooks from before the current approach | Good for mechanisms. Check the conditions. |
| Standards and registers | ISO, IEEE, NIST, IETF, regulators' guidance, patents | Good for definitions and settled practice. |
| Informal | Forums, wikis, blogs, social posts | Leads only. Confirm in code, a paper, or a test of your own. |

**Sites behind a login.** Do not scrape them while logged in; that breaks their terms and can cost the user their account. Look for an API you are allowed to use, including third parties with a free tier. If there is none, record the site as one you could not search.

## Following a lead

- **Backward:** open the source's references to find where the idea comes from.
- **Forward:** search the exact title in a citation index and in code search, for critiques and implementations.
- **Sideways:** when a source mentions an odd term in passing, search that term together with a different field, not with your own problem's name.

## Keep a coverage table

| Field or channel | Exact query | Result: found, empty, not searched, cannot search | Checked in the original? |
|---|---|---|---|

At the end, list any job from your first step that nothing answered. Otherwise the gap disappears without anyone deciding to accept it.

## Before you rely on a source

- Record the exact version, commit, or edition, and the section, table, or line.
- Look for a license file. A badge or a line in the README is not a license, so do not adopt the code until you find one.
- Drop any section or page number you did not see yourself.
