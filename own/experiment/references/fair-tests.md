# Fair tests

## The cases

- **Prefer real failures,** then cases written by people who know the field, then made-up ones. Label made-up cases, including any you rebuilt from memory. They check that the machinery runs, not that the product is good.
- **Fix the data and record hashes** of the inputs, labels, and splits. Put near-copies, revisions, and items from the same source on the same side of a split. Keep answers, and anything learned later, out of the inputs and search indexes. If something leaks, rebuild the split.
- **Include near misses and questions with no answer.** Without them, matching keywords or always answering can pass for skill.

## The comparison

- **Measure the noise first.** Rerun the unchanged build and score it again. A difference smaller than that is noise.
- **Check that the change arrived.** For each run, record whether the change was delivered, tried but failed, mixed up with another setup, or unknown. The main result counts every run you assigned. Report "only the runs where it worked" as a side note.
- **Keep three counts apart:** separate cases, repeats of a case, and retries. Repeats make each case's score steadier but do not tell you about more cases. A pass on the third try is not a first-try pass.
- **Match the conditions:** hardware, context size, and budget. Do not compare elapsed time across providers. When testing search or retrieval, keep the amount of text fetched the same, or you will measure "more text" and call it better ranking.
- **Count the full cost over the same cases for every arm (each version you compare):** model calls, retries, failures, tools, setup, and judging. Separate one-time costs from running costs, and mark what you could not measure.
- **If A and B together win,** test neither, A, B, and both under the same conditions before you credit either one.

## More than two arms

If you cannot run every arm on every item, give each item a random, balanced subset, so each pair of arms meets as evenly as the budget allows. Randomize and record the order. Report gaps instead of quietly dropping the hard items.

## When something underneath changes

If the runtime, the scorer, or the data changes partway, stop combining results from before and after. Set aside only the results that depended on what changed, and run those again.
