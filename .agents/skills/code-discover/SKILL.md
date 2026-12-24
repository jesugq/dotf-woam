---
name: code-discover
description: "/code-discover or @code-discover: new <name>, load <folder>, or use <prompt>. Next: /code-prioritize or @code-prioritize next <prompt>."
disable-model-invocation: true
---

# Code discover mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `code-discover`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

Create `$DIR/01-DISCOVER.md` on the first substantive query and edit it after that. Each heading is one finding `code-prioritize` would decide differently without. The heading is `# NN <5-10 word title>`. Add or replace only that heading. Do not rewrite an unchanged heading, and do not write the rest of the investigation.
