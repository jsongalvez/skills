---
name: cut-explainers
description: "Remove explainer text from an app's screens and add a lint that keeps it out. Use for /cut-explainers, 'this screen has too much text', 'cut the helper text', or a sweep of a UI for subtitles, hints and helper copy. For prose, use unslop instead."
---

# Cut explainers

A screen says what it needs through layout, labels and live values. A sentence that explains the screen is a sign that the screen is not clear yet, so fix the screen and remove the sentence.

## Sort every line of text

Find the text first: subtitles, taglines, dialog paragraphs, hints, empty-state notes, legends. Then apply the first rule that fits:

1. **It repeats the title, the shell or the row.** Remove it.
2. **It explains what a button does.** Put the effect on the button: "Send to office", not "Submit" plus a sentence. "Void session", not "Confirm".
3. **It describes a value the app knows.** Show the value: a date range, a count, a branch name.
4. **It explains why a panel is empty for this person.** Hide the panel.
5. **It warns about something that can't be undone.** Keep one line of at most 10 words on that dialog. It states the consequence only: "Totals freeze. Undo within 48 hours."
6. **The screen makes no sense without it.** Fix the layout or the order of steps. Stop and show the user if that needs a design decision.

Keep error messages, field labels, and text the law or a contract requires. An error says what went wrong and what to do next, and this skill does not shorten it into a riddle.

Don't replace an explainer with a tooltip or an info icon. That is the same text, one tap further away.

## Keep the meaning

Before you remove a line, check that a person can still tell what will happen when they tap. Check the risky actions first: delete, void, send, pay. If removing the line makes an action unclear, rule 2 or rule 5 applies.

Use the words the user's people use. When people can't parse a label, replace it and record the swap in the lint.

## Add the lint

A sweep without a lint comes back within weeks. Add one test that runs with the unit tests and scans the UI source. `references/copy.test.example.ts` is a working version for Svelte from company_app (`web/tests/unit/copy.test.ts`). Adapt the file walk and the element matching to the project's framework. Keep these parts:

- **Page subtitles:** static text fails. A live value passes only on a short allowlist, and each entry says why.
- **Helper elements:** at most 5 words, so they hold a label and a value, not a sentence.
- **Dialogs:** at most one consequence line, at most 10 words.
- **Banned labels:** each entry holds the old word, the word that replaced it, the commit that made the swap, and an example. A test proves each pattern catches its own example, so a pattern can't rot into a no-op.
- **Errors name the fix:** every failure gives file, line and what to do. An agent that trips the lint then knows what to change.

Count the words a reader sees: drop tags and block markers, and reduce expressions to the string literals inside them.

Don't weaken the lint to get past it. If it fails on your own new text, reword the text. Add an allowlist entry only for a live value, and write the reason on that entry.

## Prove it

1. Make the lint fail first: run it before the sweep, or put an old line back. Show the output.
2. Run the sweep until the lint passes.
3. Run the app's tests. Text changes break tests that look elements up by their text.
4. Take before and after screenshots of the changed screens, and look at them. Check that nothing else moved and that no panel is left empty.
5. List what you kept and why, so the user can overrule each one.
