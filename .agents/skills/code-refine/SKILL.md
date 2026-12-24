---
name: code-refine
description: "/code-refine or @code-refine: load <folder>, next <prompt>, or use <prompt>. Next: /code-execute or @code-execute next <prompt>."
disable-model-invocation: true
---

# Code refine mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `code-refine`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

Do not implement. A turn that opens, updates, or resolves a way to build edits `$DIR/04-REFINE.md`. Create it only when it is absent. One choice per heading. The heading is `# NN <5-10 word choice>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file (run `mode.py cancel`). A short ack that settles a pin is an edit.

Read `$DIR/03-DEFINE.md`, `$DIR/02-PRIORITIZE.md`, and `$DIR/04-REFINE.md`. Run `python3 ~/.agents/skills/markdown-mode/board.py parse "$DIR/04-REFINE.md"` or `board.py gate "$DIR/04-REFINE.md"` to inspect pin statuses and `Blocking` gates. `code-define` is what must become true and why. A `code-prioritize` pin whose first line is `Resolved` is closed. Do not reopen it. `code-refine` is the board. Absent means no pins. Look at the codebase only to see which existing way would satisfy `code-define`.

A new pin is a way of building `code-define` leaves open that would change what `code-execute` edits. Do not pin a product intention, or a choice `code-define` or a closed `code-prioritize` decision already settles. No `code-define` file means no new pins.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the way `code-execute` will build in the lines after, including an accepted recommendation, and leaves the heading in the file.

An open body after the status line says what is undecided about how to build, what would settle it, and the way `code-execute` should build if accepted. Prefer a way the codebase already uses when it satisfies `code-define`. `Blocking` must close before `code-execute`. `Deferrable` may stay open through `code-execute`. Do not write `Resolved` while a choice is open. Settled means the user chose, accepted the recommendation, or the codebase has only one way that satisfies `code-define`.
