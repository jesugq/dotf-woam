---
name: use-subagent
description: Apply subagent model rules when a mode or utility skill launches a subagent. Enforces the Cursor fast and expensive model ban and passes through on OpenCode. Read only when launching a subagent.
disable-model-invocation: true
---

# Use subagent

This skill has no folder, no timer, and no ack. markdown-mode already set those. Read this file when a mode or utility skill launches a subagent, or when the caller's `use` list matched `use-subagent`. Do not Read this file for `new` or `load`.

## Model ban (Cursor)

Fast and expensive. This covers Bugbot and every other subagent this run starts on Cursor.

- Fast: the slug contains `fast`. Do not pass `composer-2.5-fast`.
- Expensive: the slug contains `max` or `xhigh`.

Do not inherit a parent slug that contains `fast`, `max`, or `xhigh`. Strip `-fast`, then `-max`, then `-xhigh`, when the result is listed. `composer-2.5-fast` becomes `composer-2.5`. Do not launch when the stripped slug is not listed. Omit `model`, or pass `inherit`, when the parent slug contains none of those tokens.

## OpenCode

OpenCode does not use Cursor `-fast`, `-max`, `-xhigh`, or `inherit` model slugs. Pass through without slug rewriting when running on OpenCode.
