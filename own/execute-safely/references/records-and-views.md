# Recording what happened, and showing it

Use this for a job whose status, cost, or history someone will want to see, or when you need to know later what really ran.

If one lookup answers the question today, run it and answer. Build nothing.

## Record events as they happen

- **Write each event once, where it happens, and never edit it.** Start a run with its purpose, code version, inputs, settings, and output location. Then add numbered events.
- **Save the intention to disk before an outside call, and the result after it.** If the program dies in between, the record shows a call with no answer instead of nothing. Record refusals too, and how the run ended.
- **Record time, tokens, and cost,** and write "unknown" when a figure is missing.
- **Keep raw output as it came.** Anything cleaned or summarized is a separate file that says which raw data and code version it came from.
- Leave secrets out.

If one part of a system reads its data out of text made for people, such as a table, a page, or a chat message, have the producer write structured records instead, and build the text from those.

## Build every page from the records

- Generate it. A page someone edits by hand will drift from what happened.
- Put first what the reader came for: what needs them, how results compare with the plan, what is running and what is next, what it has cost and what is left, and what changed since last time.
- Count what is not shown: filtered, unmatched, cut off. A total that silently drops rows is wrong.
- Link it from the place the user already opens, so it cannot be lost.

## Check that it shows trouble

Before you rely on a page, break a scratch copy of the records: stop a run halfway, delete a file, leave out a cost. Each should look clearly wrong on the page. Blank and green are the two failures to look for.
