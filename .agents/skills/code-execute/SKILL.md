---
name: code-execute
description: "/code-execute or @code-execute: load <folder>, next <prompt>, or use <prompt>."
disable-model-invocation: true
---

# Code execute mode

Load the `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. Parameters live in `registry.py` under `code-execute`.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.

One message that asks for the work, or agrees to it, does the whole pass. Any wording counts. A turn that only runs commands writes nothing. Read `$DIR/03-DEFINE.md`, `$DIR/02-PRIORITIZE.md`, and `$DIR/04-REFINE.md` once. `code-define` is what must become true and why. A `code-prioritize` pin whose first line is `Resolved` wins over a conflicting `code-define` sentence. No `code-refine` file means do not invent the architecture. A `code-refine` pin whose first line is `Resolved` is how to build. Follow it. Do not pick another way.

Run preflight after `begin` to check `04-REFINE.md` `Blocking` pins, `# AC` first-pass Bugbot status (`run_bugbot`), `# AD` commit standards, and `# AF` changed test files:

```
python3 ~/.agents/skills/markdown-mode/execute.py preflight "$DIR" --repo <repo_path> [--linear-url <url>]
```

If Linear needs auth or no Linear URL was provided, stop after `# AA`. If preflight reports open `Blocking` pins in `04-REFINE.md`, do not invent the choice, record the stop, and do only the work that does not depend on it. Those are the only stops. Do not stop between product headings.

Implement every product heading `code-refine` and the user message require. Then write `# AA`, the product headings, `# AB`, `# AC`, `# AD`, `# AE`, and `# AF` in the same pass. On the Linear stop, write `# AA` only. Write `$DIR/05-EXECUTE.md` once at the end of the pass, not once per heading. Create that file when it is absent. Record each product heading as one thing that was done, including the approach used, as fact. No untaken option, open question, or restatement of `code-define`.

The file shows `# AA`, the product headings, `# AB`, `# AC`, `# AD`, `# AE`, and `# AF`, with product work between `# AA` and `# AB`. Omit an empty section. Number product headings from `01` in file order. Do not change `# AA`, `# AB`, `# AC`, `# AD`, `# AE`, or `# AF`. A Linear auth check may overwrite `# AA`. A Linear requirements pass may overwrite `# AB`. Fixing a Bugbot finding, or running Bugbot again, may overwrite `# AC`. A standards pass may overwrite `# AD`. A `# AE` pass may overwrite `# AE`. A test-file pass may overwrite `# AF`.

These headings appear in this order:

- `# AA` confirms Linear authentication (`needsAuth` in the `linear` MCP namespace means not authenticated) and a Linear URL. Record the URL when provided. If unauthenticated or no URL, refuse and stop this file after `# AA`.
- `# AB` reads that issue and records which of its title, description, and comments the change may have missed.
- `# AC` runs Bugbot when `execute.py preflight` returns `run_bugbot: true` (or when `use` matched `use-bugbot`). Read `use-bugbot` after `begin` and follow it. Record every finding and how to fix it. Do not apply fixes in `# AC`. Later `next` or `count` passes skip Bugbot and write `Bugbot did not run` unless this turn ran Bugbot.
- `# AD` records the `execute.py preflight` (or `execute.py ad <linear_url> --repo <repo_path>`) result checking for a `[ISSUE_ID]` commit anywhere on the branch. Branch name and staging merges do not fail the check.
- `# AE` writes `Pull Request ready` or `Pull Request not ready` plus missing section ids, verified with `python3 ~/.agents/skills/markdown-mode/execute.py ae "$DIR/05-EXECUTE.md"`.
- `# AF` lists each test file returned by `execute.py preflight` (or `execute.py af --repo <repo_path>`) with a short description of what it tests. Do not run tests. Do not list tests after the ack.

Do not run test suites or test runners. Do not run rspec, QUnit, ember test, pnpm test, `sp rspec`, `sp exec test:browser`, dockerized test containers, or a retry loop around those. Do not start, stop, or probe containers in order to test. For any non-Bugbot subagent, follow `use-subagent`.
