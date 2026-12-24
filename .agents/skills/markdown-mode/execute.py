#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from board import check_gate
from mode import parse_sections

ISSUE_URL_RE = re.compile(r"https?://linear\.app/[^\s)]+/issue/([A-Z]{2,10}-\d+)", re.I)
ISSUE_ID_RE = re.compile(r"\b([A-Z]{2,10}-\d+)\b")
TEST_FILE_RE = re.compile(
    r"(^|/)(spec|tests?|__tests__)/|"
    r"(_spec\.|\.spec\.|\.test\.|-test\.|_test\.|(^|/)test_[^/]+$)",
    re.I,
)


def _git(repo, *args):
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
    )
    return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()


def detect_base_branch(repo, override=None):
    if override:
        return override
    rc, out, _ = _git(repo, "symbolic-ref", "refs/remotes/origin/HEAD")
    if rc == 0 and out:
        return out.rsplit("/", 1)[-1]
    for cand in ("main", "master"):
        rc, _, _ = _git(repo, "rev-parse", "--verify", f"origin/{cand}")
        if rc == 0:
            return f"origin/{cand}"
        rc, _, _ = _git(repo, "rev-parse", "--verify", cand)
        if rc == 0:
            return cand
    return None


def extract_issue_id(text):
    if not text:
        return None
    m = ISSUE_URL_RE.search(text)
    if m:
        return m.group(1).upper()
    m = ISSUE_ID_RE.search(text)
    return m.group(1).upper() if m else None


def check_ad(linear_ref, repo=".", base=None):
    issue_id = extract_issue_id(linear_ref)
    if not issue_id:
        return {"passed": False, "issue_id": None, "reason": "no Linear issue id found"}

    base_ref = detect_base_branch(repo, base)
    rc, head, _ = _git(repo, "rev-parse", "HEAD")
    if rc != 0:
        return {"passed": False, "issue_id": issue_id, "reason": "not a git repository"}

    rev_range = f"{base_ref}..HEAD" if base_ref else "-n50"
    if base_ref:
        rc, out, _ = _git(repo, "log", rev_range, "--format=%H\t%s")
    else:
        rc, out, _ = _git(repo, "log", "-n", "50", "--format=%H\t%s")

    # Fallback if currently on base branch (empty base..HEAD)
    if rc == 0 and not out:
        rc, out, _ = _git(repo, "log", "-n", "20", "--format=%H\t%s")

    token = f"[{issue_id}]"
    matches = []
    if rc == 0 and out:
        for line in out.splitlines():
            parts = line.split("\t", 1)
            if len(parts) == 2 and token.lower() in parts[1].lower():
                matches.append({"commit": parts[0], "subject": parts[1]})

    return {
        "passed": bool(matches),
        "issue_id": issue_id,
        "base": base_ref,
        "matches": matches,
    }


def list_changed_tests(repo=".", base=None):
    base_ref = detect_base_branch(repo, base)
    files = set()
    cmds = [
        ("diff", "--name-only"),
        ("diff", "--cached", "--name-only"),
        ("ls-files", "--others", "--exclude-standard"),
    ]
    if base_ref:
        cmds.insert(0, ("diff", "--name-only", f"{base_ref}...HEAD"))
    for args in cmds:
        rc, out, _ = _git(repo, *args)
        if rc == 0 and out:
            for line in out.splitlines():
                s = line.strip()
                if s:
                    files.add(s)
    test_files = sorted(f for f in files if TEST_FILE_RE.search(f))
    return {"base": base_ref, "test_files": test_files}


def check_ac_first_pass(folder):
    exec_path = Path(folder) / "05-EXECUTE.md"
    if not exec_path.is_file():
        return True
    sections = parse_sections(exec_path.read_text(errors="replace"))
    return not any(key == "AC" for key, _, _ in sections)


def _find_url_in_exec(folder):
    exec_path = Path(folder) / "05-EXECUTE.md"
    if not exec_path.is_file():
        return None
    m = ISSUE_URL_RE.search(exec_path.read_text(errors="replace"))
    return m.group(0) if m else None


def preflight(folder, repo=".", linear_url=None, base=None):
    d = Path(folder)
    gate = check_gate(d / "04-REFINE.md", require_file=False)
    run_bugbot = check_ac_first_pass(d)
    url = linear_url or _find_url_in_exec(d)
    issue_id = extract_issue_id(url) if url else None
    ad = check_ad(url, repo=repo, base=base) if url else {"passed": False, "issue_id": None, "reason": "no Linear URL provided"}
    af = list_changed_tests(repo=repo, base=base)
    return {
        "refine_gate": gate,
        "run_bugbot": run_bugbot,
        "linear_url": url,
        "issue_id": issue_id,
        "ad": ad,
        "af": af,
    }


def _has_positive_flag(text, fail_rx):
    cleaned = re.sub(
        r"\b(no|none|nothing|zero|0|not\s+any)\b[^.\n]{0,30}\b(missed|misses|miss|missing|failed|findings?|issues?|gaps?|unfulfilled)\b",
        "",
        text or "",
        flags=re.I,
    )
    return bool(fail_rx.search(cleaned))


def check_ae(exec_path):
    p = Path(exec_path)
    if not p.is_file():
        return {"verdict": "Pull Request not ready", "missing_sections": ["AA", "AB", "AC", "AD"]}

    sections = {key: body for key, _, body in parse_sections(p.read_text(errors="replace"))}
    missing = []

    aa = sections.get("AA", "")
    if not aa or re.search(r"\b(not authenticated|needsauth|no url|no linear url|refused)\b", aa, re.I):
        missing.append("AA")

    ab = sections.get("AB", "")
    if not ab or _has_positive_flag(ab, re.compile(r"\b(missed|missing requirement|not met|unfulfilled|incomplete)\b", re.I)):
        missing.append("AB")

    ac = sections.get("AC", "")
    if not ac or not re.search(r"bugbot found no bugs", ac, re.I):
        missing.append("AC")

    ad = sections.get("AD", "")
    if not ad or _has_positive_flag(ad, re.compile(r"\b(no commit|miss|missed|failed|missing|not found)\b", re.I)):
        missing.append("AD")

    verdict = "Pull Request ready" if not missing else "Pull Request not ready"
    return {"verdict": verdict, "missing_sections": missing}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="execute.py")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_pre = sub.add_parser("preflight")
    p_pre.add_argument("dir")
    p_pre.add_argument("--repo", default=".")
    p_pre.add_argument("--linear-url", default=None)
    p_pre.add_argument("--base", default=None)

    p_ad = sub.add_parser("ad")
    p_ad.add_argument("linear_ref")
    p_ad.add_argument("--repo", default=".")
    p_ad.add_argument("--base", default=None)

    p_af = sub.add_parser("af")
    p_af.add_argument("--repo", default=".")
    p_af.add_argument("--base", default=None)

    p_ae = sub.add_parser("ae")
    p_ae.add_argument("file")

    args = parser.parse_args(argv)
    if args.cmd == "preflight":
        res = preflight(args.dir, repo=args.repo, linear_url=args.linear_url, base=args.base)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "ad":
        res = check_ad(args.linear_ref, repo=args.repo, base=args.base)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.cmd == "af":
        res = list_changed_tests(repo=args.repo, base=args.base)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "ae":
        res = check_ae(args.file)
        print(json.dumps(res, indent=2))
        return 0 if res["verdict"] == "Pull Request ready" else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
