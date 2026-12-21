---
name: bugbot-usage
description: Run Bugbot from snap, plan, or code modes when verb use matches this name. Applies the fast and expensive model ban. Read only after that match.
disable-model-invocation: true
---

# Bugbot usage

This skill has no folder, no timer, and no ack. markdown-mode already set those. Read this file when the caller's `use` list matched `bugbot-usage`, or when the caller is `code-execute` on the first work pass (`$DIR/05-EXECUTE.md` is absent, or that file has no `# AC` heading). Do not Read `review-bugbot`. Do not Read this file for `new` or `load`. Do not Read this file on a later `code-execute` `next` or `count`.

## Model ban

Fast and expensive. This covers Bugbot and every other subagent this run starts.

- Fast: the slug contains `fast`. Do not pass `composer-2.5-fast`.
- Expensive: the slug contains `max` or `xhigh`.

Do not inherit a parent slug that contains `fast`, `max`, or `xhigh`. Strip `-fast`, then `-max`, then `-xhigh`, when the result is listed. `composer-2.5-fast` becomes `composer-2.5`. Do not launch when the stripped slug is not listed. Omit `model`, or pass `inherit`, when the parent slug contains none of those tokens.

## Run

Review the diff in this turn. Do not launch a subagent when either of these is true:

- `bugbot` is not an available subagent type. It is available only when the Task or Subagent tool is offered and its `subagent_type` enum includes `bugbot`.
- This run is already the Bugbot reviewer. That is true when the task description is `Bugbot`, or the prompt has the Bugbot review shape: a `Full Repository Path:` line with an absolute repository path, and a `Diff:` line whose value is `branch changes`, `uncommitted changes`, or `natural language`.

When you review in place, compute the diff the same way the review subagent would. Use `branch changes` unless the user asked for uncommitted changes only. Do not call Task or Subagent.

Launch exactly one `bugbot` subagent only when `bugbot` is available and this run is not already the Bugbot reviewer:

- `run_in_background: false` unless the user asked to run in background
- `description: "Bugbot"`
- `subagent_type: "bugbot"`
- Follow the model ban. Do not pass a banned slug.

Do not compute the diff yourself before a launch. Set Full Repository Path to the absolute path of the git repository that contains the changes. That repository may be a subfolder of the current workspace. Do not change the workspace root to reach it.

Do not pass `Base Branch` unless the current branch or PR must compare against a branch other than the repository default.

If the user asked to review a specific PR or branch, check that target out before launch. If Git refuses to switch, record the blocker in the caller file. Do not stash unless the user confirmed.

Use this prompt shape:

```text
Full Repository Path: <absolute repository path>
Diff: <one of: "branch changes", "uncommitted changes">
Base Branch: <only include this line when reviewing branch changes against a known specific base branch>
Custom Instructions: <only include this line when the user gave specific review instructions>
```

Default to `branch changes`. Use `uncommitted changes` when the user asked for uncommitted, local, dirty, or not-yet-committed changes.

If a launched subagent fails before findings, retry once. Stop after that retry. Record the short error in the caller file.

## Apply

Do not fix findings unless the caller says to apply them. code-execute does not apply them in `# AC`.

## Record

Write the result into the caller's file before the mode shell. Do not print findings in chat.

- code-execute: heading `# AC`
- plan-execute: heading `# Bugbot`, before `# AZ`
- any other caller: the heading this turn edits

Record every finding and how to fix it. If there is no diff, write that. If there are no issues, write `Bugbot found no bugs`. If a launch is impossible, write that Bugbot ran in place or did not run, and why.
