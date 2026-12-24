---
name: plan-prioritize
description: "/plan-prioritize or @plan-prioritize: load <folder>, next <prompt>, or use <prompt>. Next: /plan-define or @plan-define next <prompt>."
disable-model-invocation: true
---

# Plan prioritize mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: load | next | use
root: areas/plans
file: $DIR/02-PRIORITIZE.md
macos: $HOME/Development/areas/plans
linux: $HOME/Sync/areas/plans
load: -
need: 01-DISCOVER.md
prev: plan-discover
curr: plan-prioritize
next: plan-define
use: use-bugbot
sect: heading
```

`load`, `next`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

A turn that opens, updates, or resolves an ambiguity edits that file. Create it only when it is absent. One ambiguity per heading. The heading is `# NN <5-10 word ambiguity>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file. A short ack that settles a pin is an edit.

Read `$DIR/01-DISCOVER.md` and `$DIR/02-PRIORITIZE.md`. The plan-discover file is the investigation. The plan-prioritize file is the board. Absent means no pins. A new pin is a choice the plan-discover file leaves open that would change the final document. Do not pin what it already settles. No plan-discover file means no new pins. Leave the section plan for plan-refine.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the decision in the lines after, including an accepted recommendation, and leaves the heading in the file.

If document type is not already settled, open or resolve a pin for `doc_type` with exactly one of `prd`, `tdd`, or `issue`. `Blocking` pins must close before plan-define. `Deferrable` pins may stay open through plan-define.

`issue` is a Linear issue. Use the Platform Feature Template unless the user states another template. Copy the template from this skill. Do not load the template from Linear. A missing Linear login does not stop this mode.

The template name is Platform Feature Template. The team is IDT. The priority is No priority. The status is Backlog. The label is No Product Review.

The description headings are:

- Background
- Requirements
- Implementation Notes
- Notes for QA

Keep the placeholder under each heading.

````
### Background

<Provide some context behind the changes for future teammates that may be investigating the feature.>

### Requirements

<From a business standpoint, what are the requirements for the feature.>

1. 

### Implementation Notes

<Leave any notes here that will help an engineer build the feature. For example, any helpful documentation or Slack discussions.>

* 

### Notes for QA

<Leave any notes here that will help a QA test your feature. This can be anything from notes/screenshots/video of behavior to look out for.>

* 
````
