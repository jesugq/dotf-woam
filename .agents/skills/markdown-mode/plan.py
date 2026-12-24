#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

from board import check_gate, parse_board

ISSUE_METADATA = {
    "template": "Platform Feature Template",
    "team": "IDT",
    "priority": "No priority",
    "status": "Backlog",
    "label": "No Product Review",
}

ISSUE_TEMPLATE = """Template: Platform Feature Template
Team: IDT
Priority: No priority
Status: Backlog
Label: No Product Review

### Background

<Provide some context behind the changes for future teammates that may be investigating the feature.>

### Requirements

<From a business standpoint, what are the requirements for the feature.>

1. 

### Implementation Notes

<Leave any notes here that will help an engineer build the feature. For example, any helpful documentation or Slack discussions.>

* 

### Notes for QA

<Leave any notes here that will help a QA test your feature. This can be anything from notes/screenshots/video of behavior to look out for.>

* 
"""

SECTION_MAPS = {
    "prd": (
        ("problem", re.compile(r"\bproblem\b", re.I)),
        ("demand/source", re.compile(r"\b(demand|source)\b", re.I)),
        ("desired outcome", re.compile(r"\b(desired\s+outcome|outcome)\b", re.I)),
        ("success criteria", re.compile(r"\b(success\s+criteria|success\s+metrics?|measurable\s+success)\b", re.I)),
        ("scope", re.compile(r"\bscope\b", re.I)),
        ("constraints", re.compile(r"\bconstraint", re.I)),
        ("risks/caveats", re.compile(r"\b(risk|caveat)", re.I)),
    ),
    "tdd": (
        ("objective", re.compile(r"\bobjective\b", re.I)),
        ("background", re.compile(r"\bbackground\b", re.I)),
        ("goals/non-goals", re.compile(r"\b(goals?|non-goals?)\b", re.I)),
        ("overview/design", re.compile(r"\b(overview|design)\b", re.I)),
        ("alternatives", re.compile(r"\balternative", re.I)),
        ("caveats", re.compile(r"\bcaveat", re.I)),
        ("testing/rollout", re.compile(r"\b(testing|test\s+plan|rollout)\b", re.I)),
    ),
    "issue": (
        ("Background", re.compile(r"\bbackground\b", re.I)),
        ("Requirements", re.compile(r"\brequirements?\b", re.I)),
        ("Implementation Notes", re.compile(r"\bimplementation\s+notes?\b", re.I)),
        ("Notes for QA", re.compile(r"\bnotes?\s+for\s+qa\b", re.I)),
    ),
}


def resolve_doc_type(folder, override=None):
    if override in SECTION_MAPS:
        return override
    d = Path(folder)
    for fname in ("04-REFINE.md", "02-PRIORITIZE.md"):
        b = parse_board(d / fname)
        if b["doc_type"] in SECTION_MAPS:
            return b["doc_type"]
    return None


def missing_sections(doc_type, text):
    if doc_type not in SECTION_MAPS:
        return []
    return [label for label, rx in SECTION_MAPS[doc_type] if not rx.search(text or "")]


def check_aa(folder, doc_type_override=None):
    d = Path(folder)
    refine_path = d / "04-REFINE.md"
    gate = check_gate(refine_path, require_file=True)
    doc_type = resolve_doc_type(d, doc_type_override)

    issues = []
    if doc_type not in SECTION_MAPS:
        issues.append("doc_type is not resolved to prd, tdd, or issue")
    if not gate["passed"]:
        issues.extend(gate["reasons"])

    missing = []
    if doc_type in SECTION_MAPS and refine_path.is_file():
        refine_text = refine_path.read_text(errors="replace")
        missing = missing_sections(doc_type, refine_text)
        if missing:
            issues.append(f"required section map missing in 04-REFINE.md: {', '.join(missing)}")

    return {
        "ready": not issues,
        "doc_type": doc_type,
        "blocking_pins": gate["blocking_pins"],
        "missing_sections": missing,
        "issues": issues,
    }


def check_az(folder, doc_type_override=None):
    d = Path(folder)
    exec_path = d / "05-EXECUTE.md"
    doc_type = resolve_doc_type(d, doc_type_override)
    if not exec_path.is_file():
        return {
            "verdict": "Document not ready",
            "doc_type": doc_type,
            "missing_sections": ["05-EXECUTE.md missing"],
        }
    text = exec_path.read_text(errors="replace")
    missing = missing_sections(doc_type, text) if doc_type in SECTION_MAPS else ["doc_type unresolved"]
    verdict = "Document ready" if not missing else "Document not ready"
    return {
        "verdict": verdict,
        "doc_type": doc_type,
        "missing_sections": missing,
    }


def template_text(doc_type):
    if doc_type == "issue":
        return ISSUE_TEMPLATE
    if doc_type in SECTION_MAPS:
        lines = [f"Required sections for {doc_type}:"]
        for label, _ in SECTION_MAPS[doc_type]:
            lines.append(f"- {label}")
        return "\n".join(lines) + "\n"
    return ""


def main(argv=None):
    parser = argparse.ArgumentParser(prog="plan.py")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_tpl = sub.add_parser("template")
    p_tpl.add_argument("doc_type", choices=("issue", "prd", "tdd"))

    p_aa = sub.add_parser("aa")
    p_aa.add_argument("dir")
    p_aa.add_argument("--doc-type", choices=("issue", "prd", "tdd"), default=None)

    p_az = sub.add_parser("az")
    p_az.add_argument("dir")
    p_az.add_argument("--doc-type", choices=("issue", "prd", "tdd"), default=None)

    args = parser.parse_args(argv)
    if args.cmd == "template":
        sys.stdout.write(template_text(args.doc_type))
        return 0
    if args.cmd == "aa":
        res = check_aa(args.dir, args.doc_type)
        print(json.dumps(res, indent=2))
        return 0 if res["ready"] else 1
    if args.cmd == "az":
        res = check_az(args.dir, args.doc_type)
        print(json.dumps(res, indent=2))
        return 0 if res["verdict"] == "Document ready" else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
