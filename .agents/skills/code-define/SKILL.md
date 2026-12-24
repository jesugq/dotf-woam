---
name: code-define
description: "/code-define or @code-define: load <folder>, next <prompt>, or use <prompt>. Next: /code-refine or @code-refine next <prompt>."
disable-model-invocation: true
---

# Code define mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `code-define`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

Do not implement. Do not re-investigate the codebase. Create `$DIR/03-DEFINE.md` when it is absent, including the toggle turn. When the user agrees to the intentions, or asks for them to be done, that is a write. Any wording counts. Read `$DIR/02-PRIORITIZE.md` and write each pin whose first line is `Resolved` into the intention it belongs to. Do not reopen it or list rejected options. A revision changes only the intentions the user changed. A turn that only runs commands writes nothing.

Each heading is one intention `code-refine` or `code-execute` would miss without. The heading is `# NN <5-10 word intention>`. The body is prose: what must become true, and why. Do not say how. Do not name components, edit order, calls, or a procedure. Do not say how to read the file. A later heading may depend on an earlier intention being true, not on an earlier edit.
