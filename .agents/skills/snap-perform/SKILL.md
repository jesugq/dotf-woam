---
name: snap-perform
description: "/snap-perform or @snap-perform: new <name>, load <folder>, next <prompt>, or use <prompt>. One conversation file."
disable-model-invocation: true
---

# Snap perform

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: new | load | next | use
root: areas/snaps
file: $DIR/00-PERFORM.md
macos: $HOME/Development/areas/snaps
linux: $HOME/Sync/areas/snaps
load: -
need: -
prev: none
curr: snap-perform
next: none
use: use-bugbot
sect: heading
```

`new`, `load`, `next`, and `use` are accepted. `load` accepts the folder with no markdown file. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd. `00` is the file number because no later mode follows this one. `prev` is `none`. `curr` is `snap-perform`. `next` is `none`.

Create that file on the first substantive query and edit it after that. Read `$DIR/00-PERFORM.md` once when it exists. That file is the conversation. A later `load` continues from it.

One topic per heading. The heading is `# NN <5-10 word title>`. Number headings from `01` in file order. A message that continues a topic updates that heading. A new topic appends the next number. Do not rewrite an unchanged heading. Do not write a second file.

The body is the topic as it stands. Include what was asked, what was decided, and what stays open. Those three are the context a later `load` needs. The writing style comes from `markdown-mode`. This skill does not restate it.
