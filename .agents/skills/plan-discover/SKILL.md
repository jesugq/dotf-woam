---
name: plan-discover
description: "/plan-discover or @plan-discover: new <name>, load <folder>, or use <prompt>. Next: /plan-prioritize or @plan-prioritize next <prompt>."
disable-model-invocation: true
---

# Plan discover mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: new | load | use
root: areas/plans
file: $DIR/01-DISCOVER.md
macos: $HOME/Development/areas/plans
linux: $HOME/Sync/areas/plans
load: -
need: -
prev: none
curr: plan-discover
next: plan-prioritize
use: use-bugbot
sect: heading
```

`new`, `load`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

Create that file on the first substantive query and edit it after that. Each heading is one finding that could change the documentation quality or direction. The heading is `# NN <5-10 word title>`. Add or replace only that heading. Do not rewrite an unchanged heading, and do not write the rest of the investigation.

Do not write solutions, implementation steps, or final document prose in this mode. Write findings, evidence, and unknowns only. For each non-trivial claim, include a source when available. If no source is available, mark it as `Unverified`.

Track unknowns that could affect the final document quality as explicit statements in the finding body.
