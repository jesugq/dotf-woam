---
name: plan-execute
description: "/plan-execute or @plan-execute: load <folder>, next <prompt>, or use <prompt>."
disable-model-invocation: true
---

# Plan execute mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `plan-execute`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

One message that asks for the document, or agrees to it, does the whole pass. Any wording counts. A turn that only runs commands writes nothing. Read `$DIR/03-DEFINE.md`, `$DIR/02-PRIORITIZE.md`, and `$DIR/04-REFINE.md` once. Resolved `plan-prioritize` pins override conflicting `plan-define` or `plan-refine` text.

Run readiness preflight after `begin` to verify `doc_type`, closed `Blocking` pins, and the required section map:

```
python3 ~/.agents/skills/markdown-mode/plan.py aa "$DIR"
```

Do not write partial final output in multiple passes unless the user asked for a revision. Create `$DIR/05-EXECUTE.md` when it is absent. Write it once per pass at the end.

The file structure is:
- `# AA` readiness checks (from `plan.py aa "$DIR"`)
- document sections from the resolved plan
- `# Bugbot` when this turn's `use` matched `use-bugbot`
- `# AZ` final readiness verdict (verify coverage with `python3 ~/.agents/skills/markdown-mode/plan.py az "$DIR"`)

If `# AA` fails, stop after `# AA` and list what is missing.

`# AZ` must write one of:
- `Document ready`
- `Document not ready`

If not ready, list the missing or unresolved requirements by section name.

For `issue`, scaffold from `python3 ~/.agents/skills/markdown-mode/plan.py template issue` unless the user states another template. Write its metadata fields and four headings, fill each placeholder from the plan, and mark missing facts as `Unknown: ...`. Do not load the template from Linear. A missing Linear login does not stop this mode. For `prd` or `tdd`, verify required sections via `plan.py template <prd|tdd>`.

Global writing guardrails:
- No PHI or sensitive customer content
- Prefer omission over filler
- Mark unknowns as `Unknown: ...`

When `use` matched `use-bugbot`, follow that skill and write `# Bugbot` before `# AZ`. For any other subagent this mode starts, follow `use-subagent`.
