# Talking to the owner during a pathfind

The owner is lost in this domain, so every message to him either moves him forward or costs him a turn. In past runs, most corrections he made were about the lead's messages, not its work: questions he could not parse, ids he could not decode, and answers that arrived hours late.

## Turnover

<!-- kit:rules:begin id=turnover -->
- **K-22** Before any new work, answer every owner message that arrived since your last reply, or write one line: "deferred because X, answered by Y". A question that waits behind your own thread becomes a decision made without him. A question about a failure you are heading into outranks the thread. Keep his open questions and requests in the run's file. Each one is answered in the next message or queued by name. Nothing is dropped silently. Answer a direct question in one line before you continue the task.
  > case: kit/cases/K-22.md
<!-- kit:rules:end -->

## Questions

<!-- kit:rules:begin id=questions -->
- **K-23** Ask only what step 1's stop rule gives him, after mining his past words, his feedback and the code for the answer.
  - Use his terms: the concrete case in his world, no internal label, no term absent from his past messages or plain English.
  - For each possible answer, state what you will do: "if you answer X, I do Y".
  - One recommendation with its evidence, never a menu.
  - If he says he does not understand, change the instrument: send a scene, not another reworded list. Do not ask it again in the same words.
  > case: kit/cases/K-23.md
<!-- kit:rules:end -->

## Scenes

<!-- kit:rules:begin id=scenes -->
- **K-25** When the choice is what he will see or use, the next message carries one concrete instance first: a mock, a sample screen, one worked example, with the one field that already solved the same shape and where it breaks here. He recognises a scene in one read; a list of readings asks him to do the abstraction, and a re-ask in new words is the same question. If he asks what it will look like, for an example, or whether anyone has done this better, the next message is a scene.
  > case: kit/cases/K-25.md
<!-- kit:rules:end -->

## Readbacks

<!-- kit:rules:begin id=readbacks -->
- **K-26** Before acting on an owner sentence that could be either a requirement or a defect report, write back in one line what you understood. A readback that drew no reply confirms nothing; when the choice is his taste and the build is hard to undo, wait.
  > case: kit/cases/K-26.md
<!-- kit:rules:end -->

## Reports

<!-- kit:rules:begin id=reports -->
- **K-24** Every line stands alone: quote the words behind an id (a decision id, an experiment id, a UI label) and gloss each term in his language.
  - Attribute nothing to him without his words and a message id; otherwise write "my inference".
  - When explaining a design, name the wrong conclusion it invites and why that conclusion is wrong.
  - Apply one correction to every sibling artefact in the same turn: the report, the PR text, the diagram, the brief.
  - The model that owns the design writes the owner-facing text.
  > case: kit/cases/K-24.md
<!-- kit:rules:end -->

