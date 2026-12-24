---
name: use-bugbot
description: Run Bugbot from snap, plan, or code modes when verb use matches this name. Applies the fast and expensive model ban. Read only after that match.
disable-model-invocation: true
---

# Use bugbot

This skill has no folder, no timer, and no ack. `markdown-mode` already set those. Read this file when the caller's `use` list matched `use-bugbot`, or when `code-execute` preflight reports `run_bugbot: true`. Do not Read `review-bugbot`. Do not Read this file for `new` or `load`. Do not Read this file on a later `code-execute` `next` or `count`.

## Preflight

Run the preflight script to resolve the repository path, check for a diff, check out any target branch without stashing, apply `use-subagent` model rules, and build the Bugbot prompt:

```
python3 ~/.agents/skills/markdown-mode/bugbot.py --cwd <workspace_or_repo> --diff <branch|uncommitted> [--base <branch>] [--target <branch>] --parent-model <parent_slug> --available <comma_separated_listed_slugs> [--instructions <text>]
```

Default `--diff` to `branch`. Pass `uncommitted` only when the user asked for uncommitted, local, dirty, or not-yet-committed changes.

- If `ok` is `false`, record `blocker` in the caller file and stop. Do not stash unless the user confirmed.
- If `has_diff` is `false`, record that there is no diff and stop.
- If `model.action` is `refuse`, do not launch a subagent.

## Run

Do not launch a subagent when either of these is true:

- `bugbot` is not an available subagent type in the offered Task or Subagent tool enum.
- This run is already the Bugbot reviewer (task description is `Bugbot`, or prompt already has `Full Repository Path:` and `Diff:` lines).

When reviewing in place, inspect the diff directly without calling Task or Subagent.

Otherwise launch exactly one `bugbot` subagent using the script's `prompt` and `model` decision (`passthrough` omits rewriting, `inherit` omits `model` or passes `inherit`, `model` passes `model.model`):

- `run_in_background: false` unless the user asked for background
- `description: "Bugbot"`
- `subagent_type: "bugbot"`

Do not compute the diff manually before launch. If a launched subagent fails before findings, retry once, then record the short error in the caller file.

## Apply and Record

Do not fix findings unless the caller says to apply them. `code-execute` does not apply them in `# AC`.

Write the result into the caller's file before `mode.py finish`. Do not print findings in chat.

- `code-execute`: heading `# AC`
- `plan-execute`: heading `# Bugbot`, before `# AZ`
- any other caller: the heading this turn edits

Record every finding and how to fix it. If there are no issues, write `Bugbot found no bugs`. If a launch is impossible, write that Bugbot ran in place or did not run, and why.
