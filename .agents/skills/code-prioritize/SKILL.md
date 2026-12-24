---
name: code-prioritize
description: "/code-prioritize or @code-prioritize: load <folder>, next <prompt>, or use <prompt>. Next: /code-define or @code-define next <prompt>."
disable-model-invocation: true
---

# Code prioritize mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `code-prioritize`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

A turn that opens, updates, or resolves an ambiguity edits `$DIR/02-PRIORITIZE.md`. Create it only when it is absent. One ambiguity per heading. The heading is `# NN <5-10 word ambiguity>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file (run `mode.py cancel`). A short ack that settles a pin is an edit.

Read `$DIR/01-DISCOVER.md` and `$DIR/02-PRIORITIZE.md`. Run `python3 ~/.agents/skills/markdown-mode/board.py parse "$DIR/02-PRIORITIZE.md"` when inspecting pin statuses or checking `Blocking` gates (`board.py gate`). The `code-discover` file is the investigation. The `code-prioritize` file is the board. Absent means no pins. A new pin is a choice `code-discover` leaves open that would change `code-define`. Do not pin what it already settles. No `code-discover` file means no new pins. Leave code structure for `code-refine`.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the decision in the lines after, including an accepted recommendation, and leaves the heading in the file.

An open body after the status line says what is undecided in the `code-define` intention, what would settle it, and the option `code-define` should use if accepted. `Blocking` must close before `code-define`. `Deferrable` may stay open through `code-define`. Do not write `Resolved` while a choice is open. Settled means the user chose, accepted the recommendation, or the implementation already decides it.
