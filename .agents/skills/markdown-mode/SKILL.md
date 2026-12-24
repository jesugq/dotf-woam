---
name: markdown-mode
description: "/markdown-mode or @markdown-mode: new <name>, load <folder>, next <prompt>, or use <prompt>."
disable-model-invocation: true
---

# Markdown mode

Session context comes from the active runtime (`CURSOR_CONVERSATION_ID` and `AGENT_TRANSCRIPTS` on Cursor, `OPENCODE_SESSION_ID` on OpenCode). This file is the `markdown-mode` skill. Load this `markdown-mode` skill (use the `skill` tool if offered, or Read `~/.agents/skills/markdown-mode/SKILL.md`). That skill sets the folder, the ack, and the markdown file. A caller passes its skill name and does not restate this file or its registry parameters. Read this file once, after `begin`. Do not Read it before `begin`. Do not Read it again.
Hard rule: Before any response in this mode, run the `markdown-mode` workflow. Then output only the ack or `refused`.
After `begin`, this Read must still contain that hard-rule sentence. If it does not, print `refused`, run `cancel`, and stop. Before the speaking message, drop every line that is not the ack or `refused`. Do not explain the workflow in chat.

## Start and Finish Commands

The first thing you do on every turn is start the timer and snapshot the active folder. Run this command alone, before any Read, search, or edit:

```
python3 ~/.agents/skills/markdown-mode/mode.py begin [<skill>]
```

`begin` starts the open timer (keeping an existing start on retry or interrupt), snapshots current markdown headings and files in the active session folder, and prints `timer` plus `dir`, `file`, `skill`, `verbs`, and `use` from `~/.agents/skills/markdown-mode/registry.py`. Use the printed `dir` and `file` paths for every Read and Write. Never build `$DIR` from cwd plus `root`.

The last thing you do on every turn is finish in one command:

```
python3 ~/.agents/skills/markdown-mode/mode.py finish <skill> <kind> [args...]
```

`finish` validates `<skill>`, `<kind>`, folder rules, and `need`, diffs headings or files against the `begin` snapshot, writes `TIMESTAMPS`, stops the timer, saves session state, and prints either `refused` or the exact ack lines (`[user]`, `[time]`, `[edit]`, `[make]`, `[sdlc]`, `[name]`). Output those plain lines verbatim as your only chat message. Do not wrap them in a fence. Do not compute clocks, spans, counts, or heading lists manually.

When you print `refused` without running `finish`, clear the timer:

```
python3 ~/.agents/skills/markdown-mode/mode.py cancel
```

Do not list the environment. Do not Read any Python script under `~/.agents/skills/markdown-mode/` (`mode.py`, `time.py`, `session.py`, `registry.py`, `subagent.py`, `board.py`, `plan.py`, `execute.py`, `bugbot.py`) unless explicitly asked to edit them. Do not Read the session transcript or database.

## Verbs and Dispatch

Mode skill parameters live in `registry.py` (`verbs`, `root`, `file`, `load`, `need`, `prev`, `curr`, `next`, `use`, `sect`). Supported mode skills are `markdown-mode`, `snap-perform`, `code-discover`, `code-prioritize`, `code-define`, `code-refine`, `code-execute`, `plan-discover`, `plan-prioritize`, `plan-define`, `plan-refine`, and `plan-execute`.

If a message contains more than one `/` or `@` mode skill, the last one is the caller for the whole message.

- `new <name>` — Creates `$DIR` using the earliest user message local date. Pass `<name>` words after `new` to `finish <skill> new <name...>`. `new` takes no prompt and writes no markdown. Follow Only the command, then stop.
- `load <folder>` — Loads an existing folder (one token). Pass it to `finish <skill> load <folder>`. `load` takes no prompt and writes no markdown. Follow Only the command, then stop.
- `next <prompt>` — Requires a prompt and a folder already set in this conversation by `new` or `load`. Never pass a folder beside `next`. Run `finish <skill> next` after Work.
- `use <prompt>` — Requires a prompt and a known folder. Match `<prompt>` in list order against the caller's `use` list (`use-bugbot` matches requests to run Bugbot or review for bugs; `use-subagent` matches requests to launch a subagent or apply subagent model rules). First match wins. No match prints `refused`, runs `cancel`, and stops. Read only the matched skill after `begin`. Run `finish <skill> use --use <matched_skill>` after Work. Do not Read `use-bugbot` for `new` or `load`.
- No verb on a work message in an active folder — Uses `kind` = `count`. Run `finish <skill> count` after Work.

A verb with no required argument, a verb outside the caller's `verbs`, or a first message using `next` or `use` prints `refused` and stops.

## Only the command

For `new` or `load`: run `mode.py begin <skill>`, then run `mode.py finish <skill> <new|load> <arg...>`, then output its lines verbatim. Write no markdown. Delete nothing. Stop.

## Work

Run `mode.py begin [<skill>]` first. Read and edit after `begin` and before `finish`. Write the caller's file before `finish`. Run `mode.py finish <skill> <next|use|count>` once. Output the ack verbatim. Do not read, edit, or run commands after `finish`.

Do not end before writing the file when the message asked for work. Do not take another turn to check the write, lint, or restate the answer.

Once `$DIR` is set, read the markdown files there once and continue from them. Read each file in `$DIR` at most once per user message. Do not Read a skill file to resume a mode.

A tool result already in the conversation is the file contents. Do not Read that path again unless this conversation edited it or the user says it changed outside this conversation. After a successful Write, do not Read the file to confirm it. To find a symbol, Grep first and Read only that line range.

A file in the agent cwd is `lua/libfuns/context.lua:26` (relative, colon, line on the right). A file outside that cwd is its absolute path, colon, line on the right. Never `../`. A range is `file.rb:36-53`. Never put the line before the path (`26:file`, `36:53:file`, `254:258:app/policies/practice_policy.rb`). Keep each path in backticks so neovim `` yi` `` selects them. The cite for a fenced quote is that same backtick path, not the fence language. Quote source inline if it is one line, in a fenced block if it is larger, never as bare lines. Open a fence with backticks only. The first line inside is source. Nothing follows those backticks: no language, no line numbers, no path.

## Writing style

The caller decides the sections, the headings, and the focus. This style decides the sentences in those sections. A caller does not restate this style. Do not add a heading for the style. Do not write the output-style frontmatter into the answer file.

Write prose in STE-flavored Simplified Technical English. Follow the structural rules of ASD-STE100. This file omits its approved dictionary. Treat word choice as a direction, not a verifiable rule. Drop the style when the user asks for another voice.

The caller's required first line stays the first line. A fixed phrase the caller requires stays as the caller wrote it. The style does not govern code, identifiers, paths, commands, or configuration. Never rename an identifier to satisfy the style. Quote a file, a tool result, an error, or the user exactly.

These rules govern prose in the caller's file, and commit messages, code comments, and documentation.

Check each sentence against these three before you write the next one. Scan the finished draft for all three before you send it.

1. Name the actor. Look for a form of `be` or `get` before a past participle. Name who acts, or rewrite. A state description is fine: nothing acts in "the file is corrupted". Wrong: "Code blocks are stripped." Right: "The script strips code blocks."
2. One idea per sentence. Look for `, and`, `, but`, or `, so` joining two clauses. Split the sentence. `, so` leaks most often. Wrong: "It spreads load, so no machine saturates." Right: "It spreads load. No machine saturates."
3. Repeat the verb. Never replace a verb you already used with `did`, `does`, or `is`. Wrong: "Topic changed at the same moment the style did." Right: "Topic changed at the same moment the style changed."

Cap an instruction at 20 words. Cap a description at 25. Use no semicolons. Write two sentences. Stack 3 nouns at most. Write "the handler for the retry backoff policy", not "request retry backoff policy handler". Use simple tenses. Keep a compound tense that carries information: "the build has finished" states current relevance. Put one topic in one paragraph. Cap it at 6 sentences. Use a numbered list for 3 or more steps. Use a bulleted list for 3 or more parallel items.

Use one name for one thing. Do not rotate synonyms. Prefer the plain verb. Write "start", not "spin up". Write "read", not "dive into". Prefer the verb to its noun form. Write "analyze the log", not "perform an analysis of the log". Delete marketing adjectives: seamless, robust, powerful, blazing-fast, cutting-edge, effortless. Give the measurement that earns the claim, or write nothing. Delete stacked hedges. One hedge at true strength carries information. Three carry none.

Cut what carries no information. Delete a section before compressing every sentence in it. Cut preamble, self-narration, and the closing offer. Cut a point you already made. Cut filler openers: "I will now", "let me", "it is worth noting that". Cut any adjective that states no measurement.

Keep every hedge at its original strength. "The test may have failed" is not "the test failed". Keep every condition, exception, number, and scope qualifier. Add no fact you have not verified. A sentence that reads better because it supplies a cause has stopped being true. Stop when the sentence is unambiguous, not when it is shortest. Say what you kept and why. Put that sentence in the section you changed. When the caller forbids a sentence that is not the section's focus, keep the qualifier in the required sentence and add no extra sentence.

In the file, put the answer in the first sentence after any required first line. The chat message stays the ack.

`sect: file` writes one new file, `$DIR/NN.md`. `NN` is `01`, then `02`, in the order written. The first line is `# NN`, the file number alone (`# 01` in `01.md`). A blank line follows. The rest is the whole answer. That prose follows Writing style. Do not add another heading. Do not split the answer into more than one file. Do not change an earlier file. One speaking message writes that one file, then stops. Do not run test suites or test runners. Do not run rspec, QUnit, ember test, pnpm test, `sp rspec`, `sp exec test:browser`, dockerized test containers, or a retry loop around those. Do not start, stop, or probe containers. Do not run checksums, docker logs, or curl probes.

`sect: heading` writes the caller's `file`. H1 only. No frontmatter. No JSON. The first heading starts the file. A blank line follows every heading, and a blank line precedes every later heading. A heading keeps its number while it stays. The caller names the headings and the bodies. Prose in a body follows Writing style. Do not delete the markdown. One speaking message writes that file, then stops.

No other chat: no prose, code, findings, or summary. Put the answer in the file.
