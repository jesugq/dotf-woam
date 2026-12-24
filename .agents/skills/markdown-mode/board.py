#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

from mode import parse_sections

VALID_STATUSES = ("Blocking", "Deferrable", "Resolved")
DOC_TYPES = ("prd", "tdd", "issue")
BOUNDARIES = (
    ("Audience", re.compile(r"\baudience\b", re.I)),
    ("Objective", re.compile(r"\bobjective\b", re.I)),
    ("Scope boundary", re.compile(r"\bscope\b", re.I)),
    ("Success definition", re.compile(r"\bsuccess\b", re.I)),
)


def _first_nonempty_line(text):
    for line in (text or "").splitlines():
        s = line.strip()
        if s:
            return s
    return ""


def _extract_doc_type(tab, body):
    hay = f"{tab}\n{body}".lower()
    if "doc_type" not in hay and "document type" not in hay:
        return None
    lines = [ln.strip() for ln in (body or "").splitlines() if ln.strip()]
    rest = "\n".join(lines[1:]) if len(lines) > 1 else ""
    matches = re.findall(r"`?(prd|tdd|issue)`?", rest, re.I)
    unique = []
    for m in matches:
        low = m.lower()
        if low not in unique:
            unique.append(low)
    if len(unique) == 1:
        return unique[0]
    if unique:
        return unique[0]
    return None


def parse_board(path):
    p = Path(path)
    if not p.is_file():
        return {
            "exists": False,
            "path": str(p),
            "pins": [],
            "counts": {"Blocking": 0, "Deferrable": 0, "Resolved": 0, "invalid": 0},
            "blocking_pins": [],
            "invalid_pins": [],
            "doc_type": None,
        }

    text = p.read_text(errors="replace")
    sections = parse_sections(text)
    pins = []
    counts = {"Blocking": 0, "Deferrable": 0, "Resolved": 0, "invalid": 0}
    blocking = []
    invalid = []
    doc_type = None

    for key, tab, body in sections:
        status = _first_nonempty_line(body)
        valid = status in VALID_STATUSES
        if valid:
            counts[status] += 1
        else:
            counts["invalid"] += 1
            invalid.append({"num": key, "tab": tab, "status": status})
        if status == "Blocking":
            blocking.append({"num": key, "tab": tab})
        if status == "Resolved":
            dt = _extract_doc_type(tab, body)
            if dt:
                doc_type = dt
        pins.append(
            {
                "num": key,
                "tab": tab,
                "status": status,
                "valid_status": valid,
                "body": body,
            }
        )

    return {
        "exists": True,
        "path": str(p),
        "pins": pins,
        "counts": counts,
        "blocking_pins": blocking,
        "invalid_pins": invalid,
        "doc_type": doc_type,
    }


def check_gate(path, require_file=False):
    board = parse_board(path)
    passed = True
    reasons = []
    if require_file and not board["exists"]:
        passed = False
        reasons.append("board file missing")
    if board["blocking_pins"]:
        passed = False
        nums = ", ".join(p["num"] for p in board["blocking_pins"])
        reasons.append(f"open Blocking pins: {nums}")
    if board["invalid_pins"]:
        passed = False
        nums = ", ".join(p["num"] for p in board["invalid_pins"])
        reasons.append(f"invalid status on pins: {nums}")
    return {
        "passed": passed,
        "reasons": reasons,
        "counts": board["counts"],
        "blocking_pins": board["blocking_pins"],
        "invalid_pins": board["invalid_pins"],
        "doc_type": board["doc_type"],
    }


def check_boundaries(define_path):
    p = Path(define_path)
    if not p.is_file():
        return {"exists": False, "passed": False, "missing": [b[0] for b in BOUNDARIES]}
    text = p.read_text(errors="replace")
    missing = [name for name, rx in BOUNDARIES if not rx.search(text)]
    return {"exists": True, "passed": not missing, "missing": missing}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="board.py")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_parse = sub.add_parser("parse")
    p_parse.add_argument("file")

    p_gate = sub.add_parser("gate")
    p_gate.add_argument("file")
    p_gate.add_argument("--require-file", action="store_true")

    p_bound = sub.add_parser("boundaries")
    p_bound.add_argument("file")

    args = parser.parse_args(argv)
    if args.cmd == "parse":
        res = parse_board(args.file)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "gate":
        res = check_gate(args.file, require_file=args.require_file)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "boundaries":
        res = check_boundaries(args.file)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
