---
name: code-prioritize
description: "/code-prioritize or @code-prioritize: load <folder>, next <prompt>, or use <prompt>. Next: /code-define or @code-define next <prompt>."
disable-model-invocation: true
---

# Code prioritize mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: load | next | use
root: areas/codes
file: $DIR/02-PRIORITIZE.md
macos: $HOME/Development/areas/codes
linux: $HOME/Sync/areas/codes
load: -
need: 01-DISCOVER.md
prev: code-discover
curr: code-prioritize
next: code-define
use: use-bugbot
sect: heading
```

`load`, `next`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

A turn that opens, updates, or resolves an ambiguity edits that file. Create it only when it is absent. One ambiguity per heading. The heading is `# NN <5-10 word ambiguity>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file. A short ack that settles a pin is an edit.

Read `$DIR/01-DISCOVER.md` and `$DIR/02-PRIORITIZE.md`. The code-discover file is the investigation. The code-prioritize file is the board. Absent means no pins. A new pin is a choice the code-discover file leaves open that would change the code-define. Do not pin what it already settles. No code-discover file means no new pins. Leave code structure for code-refine.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the decision in the lines after, including an accepted recommendation, and leaves the heading in the file.

An open body after the status line says what is undecided in the code-define intention, what would settle it, and the option the code-define should use if accepted. `Blocking` must close before code-define. `Deferrable` may stay open through code-define. Do not write `Resolved` while a choice is open. Settled means the user chose, accepted the recommendation, or the implementation already decides it.
