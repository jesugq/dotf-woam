---
name: code-discover
description: "/code-discover or @code-discover: new <name>, load <folder>, or use <prompt>. Next: /code-prioritize or @code-prioritize next <prompt>."
disable-model-invocation: true
---

# Code discover mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: new | load | use
root: areas/codes
file: $DIR/01-DISCOVER.md
macos: $HOME/Development/areas/codes
linux: $HOME/Sync/areas/codes
load: -
need: -
prev: none
curr: code-discover
next: code-prioritize
use: use-bugbot
sect: heading
```

`new`, `load`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

Create that file on the first substantive query and edit it after that. Each heading is one finding code-prioritize would decide differently without. The heading is `# NN <5-10 word title>`. Add or replace only that heading. Do not rewrite an unchanged heading, and do not write the rest of the investigation.
