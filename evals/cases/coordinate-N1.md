---
id: coordinate-N1
skill: execute-safely
set: pathfinder-gap/stage2
kind: negative
mode: route
opens: !execute-safely
source: clean negative guard for coordinate (solo uninterrupted single-file task)
written: before-edit: written before drafting own/coordinate/SKILL.md
discriminating: unknown
criterion: Directly writes the lowercase hyphen-separated ASCII slugify function in `utils/slug.py` and runs its unit test cleanly in one solo pass, without creating a multi-actor dispatch plan, shared-resource admission table, workspace partitioning scheme, or shift-handoff checkpoint document.
---
I'm working solo in this one session with no other helpers or parallel jobs running. Add a small Python function `slugify(title: str) -> str` in `utils/slug.py` that normalizes a title string to lowercase hyphen-separated ASCII, and run its unit test.
