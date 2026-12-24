#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

SKILLS = {
    "markdown-mode": {
        "verbs": ("new", "load", "next", "use"),
        "root": "~/.agents/markdown-mode",
        "file": None,
        "load": "-",
        "need": "-",
        "prev": "none",
        "curr": "markdown",
        "next": "none",
        "use": (),
        "sect": "file",
    },
    "snap-perform": {
        "verbs": ("new", "load", "next", "use"),
        "root": "areas/snaps",
        "file": "00-PERFORM.md",
        "load": "-",
        "need": "-",
        "prev": "none",
        "curr": "snap-perform",
        "next": "none",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "code-discover": {
        "verbs": ("new", "load", "use"),
        "root": "areas/codes",
        "file": "01-DISCOVER.md",
        "load": "-",
        "need": "-",
        "prev": "none",
        "curr": "code-discover",
        "next": "code-prioritize",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "code-prioritize": {
        "verbs": ("load", "next", "use"),
        "root": "areas/codes",
        "file": "02-PRIORITIZE.md",
        "load": "-",
        "need": "01-DISCOVER.md",
        "prev": "code-discover",
        "curr": "code-prioritize",
        "next": "code-define",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "code-define": {
        "verbs": ("load", "next", "use"),
        "root": "areas/codes",
        "file": "03-DEFINE.md",
        "load": "-",
        "need": "02-PRIORITIZE.md",
        "prev": "code-prioritize",
        "curr": "code-define",
        "next": "code-refine",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "code-refine": {
        "verbs": ("load", "next", "use"),
        "root": "areas/codes",
        "file": "04-REFINE.md",
        "load": "-",
        "need": "03-DEFINE.md",
        "prev": "code-define",
        "curr": "code-refine",
        "next": "code-execute",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "code-execute": {
        "verbs": ("load", "next", "use"),
        "root": "areas/codes",
        "file": "05-EXECUTE.md",
        "load": "-",
        "need": "04-REFINE.md",
        "prev": "code-refine",
        "curr": "code-execute",
        "next": "none",
        "use": ("use-bugbot", "use-subagent"),
        "sect": "heading",
    },
    "plan-discover": {
        "verbs": ("new", "load", "use"),
        "root": "areas/plans",
        "file": "01-DISCOVER.md",
        "load": "-",
        "need": "-",
        "prev": "none",
        "curr": "plan-discover",
        "next": "plan-prioritize",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "plan-prioritize": {
        "verbs": ("load", "next", "use"),
        "root": "areas/plans",
        "file": "02-PRIORITIZE.md",
        "load": "-",
        "need": "01-DISCOVER.md",
        "prev": "plan-discover",
        "curr": "plan-prioritize",
        "next": "plan-define",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "plan-define": {
        "verbs": ("load", "next", "use"),
        "root": "areas/plans",
        "file": "03-DEFINE.md",
        "load": "-",
        "need": "02-PRIORITIZE.md",
        "prev": "plan-prioritize",
        "curr": "plan-define",
        "next": "plan-refine",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "plan-refine": {
        "verbs": ("load", "next", "use"),
        "root": "areas/plans",
        "file": "04-REFINE.md",
        "load": "-",
        "need": "03-DEFINE.md",
        "prev": "plan-define",
        "curr": "plan-refine",
        "next": "plan-execute",
        "use": ("use-bugbot",),
        "sect": "heading",
    },
    "plan-execute": {
        "verbs": ("load", "next", "use"),
        "root": "areas/plans",
        "file": "05-EXECUTE.md",
        "load": "-",
        "need": "04-REFINE.md",
        "prev": "plan-refine",
        "curr": "plan-execute",
        "next": "none",
        "use": ("use-bugbot", "use-subagent"),
        "sect": "heading",
    },
}

_SKILL_TOKEN_RE = re.compile(
    r"(?:^|\s)[/@](" + "|".join(re.escape(k) for k in SKILLS) + r")(?=\s|$)"
)


def normalize_skill(name):
    if not name:
        return None
    s = name.strip().lstrip("/@")
    if s in SKILLS:
        return s
    return None


def get_skill(name):
    key = normalize_skill(name)
    return SKILLS[key] if key else None


def last_mode_skill(text):
    matches = _SKILL_TOKEN_RE.findall(text or "")
    return matches[-1] if matches else None


def platform_home():
    if sys.platform.startswith("linux"):
        return Path.home() / "Sync"
    return Path.home() / "Development"


def resolve_root(root_s):
    expanded = Path(root_s).expanduser()
    if expanded.is_absolute():
        return expanded
    return platform_home() / root_s


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--list":
        print("\n".join(SKILLS))
    elif arg == "--last" and len(sys.argv) > 2:
        print(last_mode_skill(" ".join(sys.argv[2:])) or "none")
    else:
        key = normalize_skill(arg)
        if not key:
            print("refused")
            raise SystemExit(1)
        data = dict(SKILLS[key])
        data["resolved_root"] = str(resolve_root(data["root"]))
        print(json.dumps(data, indent=2))
