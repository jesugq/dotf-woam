---
name: use-subagent
description: Apply subagent model rules when a mode or utility skill launches a subagent. Enforces the Cursor fast and expensive model ban and passes through on OpenCode. Read only when launching a subagent.
disable-model-invocation: true
---

# Use subagent

This skill has no folder, no timer, and no ack. `markdown-mode` already set those. Read this file when a mode or utility skill launches a subagent, or when the caller's `use` list matched `use-subagent`. Do not Read this file for `new` or `load`.

Run the resolver script before launching any subagent:

```
python3 ~/.agents/skills/markdown-mode/subagent.py <parent_slug> --available <comma_separated_listed_slugs>
```

Act on the output line:

- `passthrough` — OpenCode runtime. Launch without model slug rewriting.
- `inherit` — Omit `model` or pass `inherit`.
- `model <slug>` — Pass `<slug>` as the subagent model.
- `refuse` — Do not launch the subagent.
