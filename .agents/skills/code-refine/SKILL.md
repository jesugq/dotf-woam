---
name: code-refine
description: "/code-refine or @code-refine: load <folder>, next <prompt>, or use <prompt>. Next: /code-execute or @code-execute next <prompt>."
disable-model-invocation: true
---

# Code refine mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: load | next | use
root: areas/codes
file: $DIR/04-REFINE.md
macos: $HOME/Development/areas/codes
linux: $HOME/Sync/areas/codes
load: -
need: 03-DEFINE.md
prev: code-define
curr: code-refine
next: code-execute
use: use-bugbot
sect: heading
```

`load`, `next`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

Do not implement. A turn that opens, updates, or resolves a way to build edits that file. Create it only when it is absent. One choice per heading. The heading is `# NN <5-10 word choice>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file. A short ack that settles a pin is an edit.

Read `$DIR/03-DEFINE.md`, `$DIR/02-PRIORITIZE.md`, and `$DIR/04-REFINE.md`. The code-define is what must become true and why. A code-prioritize pin whose first line is `Resolved` is closed. Do not reopen it. The code-refine file is the board. Absent means no pins. Look at the codebase only to see which existing way would satisfy the code-define.

A new pin is a way of building the code-define leaves open that would change what code-execute edits. Do not pin a product intention, or a choice the code-define or a closed code-prioritize decision already settles. No code-define file means no new pins.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the way code-execute will build in the lines after, including an accepted recommendation, and leaves the heading in the file.

An open body after the status line says what is undecided about how to build, what would settle it, and the way code-execute should build if accepted. Prefer a way the codebase already uses when it satisfies the code-define. `Blocking` must close before code-execute. `Deferrable` may stay open through code-execute. Do not write `Resolved` while a choice is open. Settled means the user chose, accepted the recommendation, or the codebase has only one way that satisfies the code-define.
