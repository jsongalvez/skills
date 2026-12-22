---
name: optimize
description: Use to improve or vet speed, latency, memory use, out-of-memory crashes, token or model-routing cost, and limits that trade one against another, or to check a performance benchmark. Finds the real bottleneck and the physical limit first, fixes the expensive case without squeezing everyone else, and proves a gain is larger than the noise.
---

# Optimize

Make it faster or cheaper where that matters, and prove that it happened.

If something is broken rather than slow, use [diagnose](../diagnose/SKILL.md). To check someone else's benchmark, use steps 1, 2, and 4.

## 1. Say what better means

- Name the measure, a realistic workload (the real mix of requests, not a toy loop), and what must not get worse: correct output, the slowest requests, memory, cost.
- Record the exact setup: hardware, operating system, drivers, runtime, model and precision, and whether caches were warm. Keep settings that carry over to other machines apart from those that suit only this one.
- Work on the biggest gap to the target, not on the part that is easiest to polish.

## 2. Find the bottleneck and the limit

- Measure what this machine can really do: bandwidth, compute, disk, round-trip time. Spec sheets are optimistic.
- Find which one runs out first. Improving any other changes nothing.
- Divide the work that has to be done by that capacity, and add the waits that cannot overlap, such as one round trip after another. No version can be faster than that on this machine, and a real workload may not get close to it. Say where you are now. If the target lies beyond it, say so before anyone spends more time.

## 3. Cut waste, then fix the expensive case

- **Remove before you tune.** Drop work nobody uses, batch, cache, fix the data layout, and remove waits. Only then look at small pieces of code.
- **When one kind of request drives the cost or the crashes,** such as a huge input or a cache miss, handle that one: separate it, meter it, cache it, or limit it. Do not lower the timeout, context size, or memory limit for everyone. That breaks requests that were fine.
- **Price model routing with the real router on the real mix,** including wrong turns, escalations, and retries. If you do not know the mix, call the figure an estimate. Do what is certain in code, send narrow yes-or-no questions to a small model you have checked, and pass its unsure answers up to a strong one. For a small one-off job, skip the tiers and make one strong call.
- **When a long history is sent again on every call,** store the shared part once and refer to it, provided the exact request can still be rebuilt. Do not merge real retries.
- **If that is not enough,** give up some generality or quality on purpose, and write down where it will break.

## 4. Prove the gain

- **Measure the noise first** by comparing the current version with itself. Then alternate old, new, old on a quiet machine, with one change at a time.
- **Check that the output is still right,** and that the timer stops after the work is finished, not when it was queued, created lazily, or handed to a GPU that has not caught up.
- **Suspect a big win.** It usually means skipped work, a swallowed error, or a cached answer. Compare it with the limit from step 2. If parts you did not touch changed too, the machine was busy.
- **For the slowest 1% or 5%,** say how many separate requests are behind the figure. A few repeats of one request do not make a tail. For model serving, report the time to first token both warm and cold, the generation speed, and the memory, each on its own.
- **Keep only what beats the noise,** and revert the rest. When several changes in a row land inside the noise, or the room left is not worth the complexity, stop and check [whether this is still the right route](../experiment/references/route-choice.md).

## Done when

- The bottleneck, the physical limit, and how close you are have been measured, not guessed.
- Each kept change beats the noise with correct output and finished work, and nothing you protected got worse.
- Requests that were fine before are still fine.
