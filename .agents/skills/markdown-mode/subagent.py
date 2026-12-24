#!/usr/bin/env python3
import argparse
import json
import sys

from session import runtime

BANNED_TOKENS = ("fast", "max", "xhigh")
STRIP_ORDER = ("-fast", "-max", "-xhigh")


def _has_banned(slug):
    low = (slug or "").lower()
    return any(tok in low for tok in BANNED_TOKENS)


def _strip_banned(slug):
    cur = slug or ""
    for suffix in STRIP_ORDER:
        while suffix in cur:
            cur = cur.replace(suffix, "")
    return cur


def resolve_model(parent_slug, available=None, rt=None):
    rt = rt or runtime()
    if rt == "opencode":
        return {"action": "passthrough", "model": None, "runtime": rt}
    parent = (parent_slug or "").strip()
    if not parent:
        return {"action": "refuse", "model": None, "runtime": rt, "reason": "missing parent slug"}
    if not _has_banned(parent):
        return {"action": "inherit", "model": "inherit", "runtime": rt}
    stripped = _strip_banned(parent)
    if not stripped or _has_banned(stripped):
        return {"action": "refuse", "model": None, "runtime": rt, "reason": "banned token remains"}
    if available:
        allowed = {s.strip() for s in available if s.strip()}
        if stripped not in allowed:
            return {
                "action": "refuse",
                "model": None,
                "runtime": rt,
                "candidate": stripped,
                "reason": "stripped slug not listed",
            }
    return {"action": "model", "model": stripped, "runtime": rt}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="subagent.py")
    parser.add_argument("parent_slug", nargs="?", default="")
    parser.add_argument("available", nargs="*")
    parser.add_argument("--available", dest="available_csv", default="")
    parser.add_argument("--runtime", dest="rt", default=None)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    avail = list(args.available)
    if args.available_csv:
        avail.extend(s.strip() for s in args.available_csv.split(",") if s.strip())

    result = resolve_model(args.parent_slug, available=avail or None, rt=args.rt)
    if args.as_json:
        print(json.dumps(result))
    else:
        action = result["action"]
        if action == "model":
            print(f"model {result['model']}")
        else:
            print(action)
    return 0 if result["action"] != "refuse" else 1


if __name__ == "__main__":
    raise SystemExit(main())
