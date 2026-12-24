---
name: plan-refine
description: "/plan-refine or @plan-refine: load <folder>, next <prompt>, or use <prompt>. Next: /plan-execute or @plan-execute next <prompt>."
disable-model-invocation: true
---

# Plan refine mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: load | next | use
root: areas/plans
file: $DIR/04-REFINE.md
macos: $HOME/Development/areas/plans
linux: $HOME/Sync/areas/plans
load: -
need: 03-DEFINE.md
prev: plan-define
curr: plan-refine
next: plan-execute
use: use-bugbot
sect: heading
```

`load`, `next`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

Do not write the final document in this mode. A turn that opens, updates, or resolves a writing choice edits that file. Create it only when it is absent. One choice per heading. The heading is `# NN <5-10 word choice>`. Change only the pins this turn opens, updates, or resolves. No board change: no ack and no file. A short ack that settles a pin is an edit.

Read `$DIR/03-DEFINE.md`, `$DIR/02-PRIORITIZE.md`, and `$DIR/04-REFINE.md`. The plan-define is what must become true and why. A plan-prioritize pin whose first line is `Resolved` is closed. Do not reopen it. The plan-refine file is the writing plan board. Absent means no pins. A new pin is a writing choice the plan-define leaves open that would change the final document. Do not pin an intention, or a choice the plan-define or a closed plan-prioritize decision already settles. No plan-define file means no new pins.

The heading text after the number is the tab. Reuse it exactly. Match the user's message to pin bodies, not heading text or answer order. One message that would settle two headings is one pin. The first line of every body is the status alone: `Blocking`, `Deferrable`, or `Resolved`. Always write it. Open means that line is `Blocking` or `Deferrable`. Closing sets that line to `Resolved` and writes the accepted structure or content choice, including an accepted recommendation, and leaves the heading in the file. Do not write `Resolved` while a choice is open. Settled means the user chose, accepted the recommendation, or the selected `doc_type` has only one structure that satisfies the plan-define.

Resolve a section plan for the selected `doc_type` before plan-execute. If `doc_type` is not resolved yet, open a `Blocking` pin for it. The plan must include:
- Required sections for this document
- Evidence plan (links, metrics, references, examples)
- Explicit omissions for non-applicable sections

Per-type minimum section map:
- `prd`: problem, demand/source, desired outcome, success criteria, scope, constraints, risks/caveats
- `tdd`: objective, background, goals/non-goals, overview/design, alternatives, caveats, testing/rollout
- `issue`: Background, Requirements, Implementation Notes, Notes for QA

`issue` has one default structure. That structure is the Platform Feature Template. Use it unless the user states another template. Copy the template from this skill. Do not load the template from Linear. A missing Linear login does not stop this mode.

The template name is Platform Feature Template. The team is IDT. The priority is No priority. The status is Backlog. The label is No Product Review.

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
