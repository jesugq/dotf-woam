---
name: plan-execute
description: "/plan-execute load <folder>, next <prompt>, or use <prompt>."
disable-model-invocation: true
---

# Plan execute mode

Call the Skill tool on the `markdown-mode` skill. That skill sets the folder, the ack, and the markdown file.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
```
verb: load | next | use
root: areas/plans
file: $DIR/05-EXECUTE.md
macos: $HOME/Development/areas/plans
linux: $HOME/Sync/areas/plans
load: -
need: 04-REFINE.md
prev: plan-refine
curr: plan-execute
next: none
use: bugbot-usage
sect: heading
```

`load`, `next`, and `use` are accepted. `load` accepts the folder name. A work message with no verb uses `count`. This mode's file is `file`. On Darwin, `$DIR` is `macos/<folder>`. On Linux, `$DIR` is `linux/<folder>`. Copy the absolute path from mode shell line 5. Do not write `root` under the repository cwd.

One message that asks for the document, or agrees to it, does the whole pass. Any wording counts. A turn that only runs commands writes nothing. Read `$DIR/03-DEFINE.md`, `$DIR/02-PRIORITIZE.md`, and `$DIR/04-REFINE.md` once. Resolved plan-prioritize pins override conflicting plan-define or plan-refine text.

Do not write partial final output in multiple passes unless the user asked for a revision. Create `05-EXECUTE.md` when it is absent. Write it once per pass at the end.

The file structure is:
- `# AA` readiness checks
- document sections from the resolved plan
- `# Bugbot` when this turn's `use` matched `bugbot-usage`
- `# AZ` final readiness verdict

`# AA` must verify:
- `doc_type` is resolved to one of `prd`, `tdd`, or `issue`
- all `Blocking` plan-refine pins are resolved
- required section map for selected `doc_type` is satisfied

If `# AA` fails, stop after `# AA` and list what is missing.

`# AZ` must write one of:
- `Document ready`
- `Document not ready`

If not ready, list the missing or unresolved requirements by section name.

Per-type acceptance checks:
- `prd`: includes problem, source of demand, desired outcome, measurable success criteria, scope boundary, constraints, and risks/caveats
- `tdd`: includes objective, background, goals/non-goals, design overview, alternatives considered, caveats, testing plan, and rollout strategy
- `issue`: Background, Requirements, Implementation Notes, Notes for QA

`issue` is a Linear issue. Write it from the Platform Feature Template unless the user states another template. Copy the template from this skill. Do not load the template from Linear. A missing Linear login does not stop this mode.

The template name is Platform Feature Template. The team is IDT. The priority is No priority. The status is Backlog. The label is No Product Review.

Write those fields in the document. Write the four headings. Fill each placeholder from the plan. Mark a missing fact as `Unknown: ...`.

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

Global writing guardrails:
- No PHI or sensitive customer content
- Prefer omission over filler
- Mark unknowns as `Unknown: ...`

When `use` matched `bugbot-usage`, follow that skill and write `# Bugbot` before `# AZ`. Other subagents this mode starts must not use a `model` slug that contains `fast`, `max`, or `xhigh`. Omit `model`, or pass `inherit`, when the parent slug contains none of those tokens.
