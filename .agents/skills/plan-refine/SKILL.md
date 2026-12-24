---
name: plan-refine
description: "/plan-refine or @plan-refine: load <folder>, next <prompt>, or use <prompt>. Next: /plan-execute or @plan-execute next <prompt>."
disable-model-invocation: true
---

# Plan refine mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `plan-refine`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

Do not write the final document in this mode. A turn that opens, updates, or resolves a writing choice edits `$DIR/04-REFINE.md`. Create it only when it is absent. One choice per heading. The heading is `# NN <5-10 word choice>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file (run `mode.py cancel`). A short ack that settles a pin is an edit.

Read `$DIR/03-DEFINE.md`, `$DIR/02-PRIORITIZE.md`, and `$DIR/04-REFINE.md`. Run `python3 ~/.agents/skills/markdown-mode/board.py parse "$DIR/04-REFINE.md"` or `board.py gate "$DIR/04-REFINE.md"` to inspect pin statuses and `Blocking` gates. `plan-define` is what must become true and why. A `plan-prioritize` pin whose first line is `Resolved` is closed. Do not reopen it. `plan-refine` is the writing plan board. Absent means no pins. A new pin is a writing choice `plan-define` leaves open that would change the final document. Do not pin an intention, or a choice `plan-define` or a closed `plan-prioritize` decision already settles. No `plan-define` file means no new pins.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the accepted structure or content choice, including an accepted recommendation, and leaves the heading in the file. Do not write `Resolved` while a choice is open. Settled means the user chose, accepted the recommendation, or the selected `doc_type` has only one structure that satisfies `plan-define`.

Resolve a section plan for the selected `doc_type` before `plan-execute`. If `doc_type` is not resolved yet, open a `Blocking` pin for it. The plan must include:
- Required sections for this document (inspect with `python3 ~/.agents/skills/markdown-mode/plan.py template <prd|tdd|issue>`)
- Evidence plan (links, metrics, references, examples)
- Explicit omissions for non-applicable sections

`issue` defaults to the Platform Feature Template unless the user states another template. Load it with `plan.py template issue` instead of calling Linear. A missing Linear login does not stop this mode.
