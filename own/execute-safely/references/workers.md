# Running several helpers at once

If you cannot start other agents here, do the parts one after another yourself and skip this page.

## Before you start any

- **Check the machine now, not after approval:** processor load, free memory, disk, and what else is running. Two heavy jobs on a small machine finish later together than one after the other.
- **Check the shared quota, and count every call.** Three helpers that each make 300 calls make 900. Put one limit at the point where the calls are made, shared by all of them, instead of trusting each to pace itself. Leave room for the user's own work. Start what fits and queue the rest.
- **On a series of similar jobs, stay with one model.** Switching throws away the prompt cache.

## Dividing the work

- Give each helper its own copy of the repo, and files that no other helper edits. A branch alone does not separate the files on disk.
- One writer owns shared lists, ledgers, and numbering. Helpers hand in their entries, and that writer adds them at the end. Three helpers each taking "the next number" will collide.
- Keep wide reading out of your own context. Send a read-only helper to read many files or pages and return a short summary.
- Plan a review after the parts come together.

If the `worker-dispatch` command is installed, `worker-dispatch preflight --json` reports disk, memory, and quota, and `worker-dispatch plan --file plan.json` refuses a split in which two helpers would edit the same files:

```json
{"waves": [{"tasks": [
  {"id": "api", "role": "grunt", "own": ["src/api/**"]},
  {"id": "ui", "role": "grunt", "own": ["src/ui/**"]}
]}]}
```

A role sets the model and what the helper may do. Built in are `grunt` (simple work on a free model), `engineer`, `fix`, `research`, and `review`; change them in `~/.config/worker-dispatch/config.json`. `worker-dispatch run --help` shows how to start one.

## Writing the brief

- State the goal, the files it may change, what must stay true, how to check the result, when to stop, and what its result is for. Point to files by path. Do not paste a whole conversation.
- Check every path and option you mention by looking. Resolve contradictions first: a read-only helper cannot start other helpers, and "confirm the remote build passes" conflicts with "push nothing".
- If it must only read, start it in a mode that cannot write. The words "read-only" in a brief do not stop anything.

## While they run

- Say who receives each result and what they do with it. Otherwise a finished job sits unseen.
- Give every job a deadline of about one and a half times its expected length, enforced by something other than the job itself, such as `timeout` or a scheduled check. Do not wait in a sleep loop, and do not count on the user to notice silence.
- When a deadline passes, look at how far the job got before you act:
  - **Slow:** output is still growing. Give it one extension.
  - **Dead:** nothing is happening. Find out why before you start it again; the same brief usually fails the same way.
  - **Blocked:** it needs input, quota, or permission. Get that, or move the work.

## When results conflict

Someone who produced neither result decides, on evidence such as a failing input or a check's output. If the evidence holds, withdraw the bad result and mark whatever was built on it. If there is none, close the complaint and say what would reopen it.
