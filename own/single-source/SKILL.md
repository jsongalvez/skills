---
name: single-source
description: Use when you are about to add, change, copy, move or remove a rule, instruction, setting, threshold, constant, path, dependency, schema or record format another place relies on, or when a reader breaks on data another part wrote. Finds every copy and reader, then gives the fact one home that reaches everyone who acts on it.
---

# Single source

A **shared fact** is anything more than one place relies on: an agent rule, a config value, a stop level, a code constant, a record format, a tool's path, a doc line. It gets one **home**: the place that states it, in the layer that owns its subject. Other places **refer** to the home (import, source, link, validate against it). The home must **reach** everyone who acts on the subject at the moment they act, wherever they start. This is single source of truth, plus reach.

Your memory of where a fact lives and who reads it is the thing that fails. Look it up.

## Steps, before the edit lands

1. **Search.** With your tools, find every place that states the fact or depends on the thing you are touching: grep the meaning and the path or name across instruction files, skills, configs, settings, crontab and units, scripts and code (text fixed in code counts, a harness prompt or a default). Read how each file is loaded: by whom, from which directory.
   Done when: you can list each hit (same / contradicts / reference) and each reader, from searches you ran.

2. **Pick the home.** The home is the layer whose subject this is (a skill for its method, the project repo for its data, code and tools, the machine file for every session, the writer for its own format) and that reaches every reader from step 1. A frozen, archived or scratch place, or a file only one actor loads while others act on the subject, is not a home: move what lives there to the owner and repoint the references you found.

3. **Make the change at the home.** Remove or repoint the other copies (removing the fact itself: first learn why it exists from its history, then drop or repoint every reader from step 1); resolve a contradiction at its owner. In code, writers and readers share one definition, and a record that breaks it fails loudly. Choose the change that is best overall: a larger fix that removes a class of drift beats a one-line edit, and a one-line edit is right when the fact already has one home that reaches everyone. Asking him: per `principles` ("Asking him anything").
   Done when: a search for the meaning finds one statement, and every reader from step 1 reaches it.

Tell the user in one line where the fact lives now and what moved.

## Examples

- A style rule that both a writer agent and a reviewer agent apply sits only in the writer's prompt: the reviewer never sees it. Its home is the style guide both load.
- Three scripts hard-code an API's base URL: the client module owns it, the scripts import it.
- A migration renames a column while a nightly report still selects the old name: the model that defines the table is the home; the report reads it from there.
