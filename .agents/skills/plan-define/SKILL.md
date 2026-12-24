---
name: plan-define
description: "/plan-define or @plan-define: load <folder>, next <prompt>, or use <prompt>. Next: /plan-refine or @plan-refine next <prompt>."
disable-model-invocation: true
---

# Plan define mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `plan-define`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

Do not write final document prose. Create `$DIR/03-DEFINE.md` when it is absent, including the toggle turn. When the user agrees to the intentions, or asks for them to be done, edit the file. Any wording counts. A revision changes only the intentions the user changed. Read `$DIR/02-PRIORITIZE.md` and write each pin whose first line is `Resolved` into the intention it belongs to. Do not reopen it or list rejected options.

Each heading is one intention `plan-refine` or `plan-execute` would miss without. The heading is `# NN <5-10 word intention>`. The body is prose: what must become true, and why. Do not say how to draft or structure the final document in this mode.

Include these boundaries in the set of `plan-define` headings (verify with `python3 ~/.agents/skills/markdown-mode/board.py boundaries "$DIR/03-DEFINE.md"`):
- Audience
- Objective
- Scope boundary
- Success definition

If one of those four is still unresolved, keep it as an explicit unresolved constraint in the heading body. Resolved `plan-prioritize` decisions override conflicting `plan-define` statements.
