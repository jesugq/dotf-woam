---
name: plan-prioritize
description: "/plan-prioritize or @plan-prioritize: load <folder>, next <prompt>, or use <prompt>. Next: /plan-define or @plan-define next <prompt>."
disable-model-invocation: true
---

# Plan prioritize mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `plan-prioritize`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

A turn that opens, updates, or resolves an ambiguity edits `$DIR/02-PRIORITIZE.md`. Create it only when it is absent. One ambiguity per heading. The heading is `# NN <5-10 word ambiguity>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file (run `mode.py cancel`). A short ack that settles a pin is an edit.

Read `$DIR/01-DISCOVER.md` and `$DIR/02-PRIORITIZE.md`. Run `python3 ~/.agents/skills/markdown-mode/board.py parse "$DIR/02-PRIORITIZE.md"` or `board.py gate "$DIR/02-PRIORITIZE.md"` to inspect pin statuses, `doc_type`, and `Blocking` gates. `plan-discover` is the investigation. `plan-prioritize` is the board. Absent means no pins. A new pin is a choice `plan-discover` leaves open that would change the final document. Do not pin what it already settles. No `plan-discover` file means no new pins. Leave the section plan for `plan-refine`.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the decision in the lines after, including an accepted recommendation, and leaves the heading in the file.

If document type is not already settled, open or resolve a pin for `doc_type` with exactly one of `prd`, `tdd`, or `issue`. `Blocking` pins must close before `plan-define`. `Deferrable` pins may stay open through `plan-define`.

`issue` is a Linear issue using the Platform Feature Template unless the user states another template. Load its metadata and headings with `python3 ~/.agents/skills/markdown-mode/plan.py template issue` instead of calling Linear. A missing Linear login does not stop this mode.
