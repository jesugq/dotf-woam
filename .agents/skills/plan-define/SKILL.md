---
name: plan-define
description: "/plan-define or @plan-define: load <folder>, next <prompt>, or use <prompt>. Next: /plan-refine or @plan-refine next <prompt>."
disable-model-invocation: true
---

# Plan define mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: load | next | use
root: areas/plans
file: $DIR/03-DEFINE.md
macos: $HOME/Development/areas/plans
linux: $HOME/Sync/areas/plans
load: -
need: 02-PRIORITIZE.md
prev: plan-prioritize
curr: plan-define
next: plan-refine
use: use-bugbot
sect: heading
```

`load`, `next`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

Do not write final document prose. Create that file when it is absent, including the toggle turn. When the user agrees to the intentions, or asks for them to be done, edit the file. Any wording counts. A revision changes only the intentions the user changed. Read `$DIR/02-PRIORITIZE.md` and write each pin whose first line is `Resolved` into the intention it belongs to. Do not reopen it or list rejected options.

Each heading is one intention plan-refine or plan-execute would miss without. The heading is `# NN <5-10 word intention>`. The body is prose: what must become true, and why. Do not say how to draft or structure the final document in this mode.

Include these boundaries in the set of plan-define headings:
- Audience
- Objective
- Scope boundary
- Success definition

If one of those four is still unresolved, keep it as an explicit unresolved constraint in the heading body. Resolved plan-prioritize decisions override conflicting plan-define statements.
