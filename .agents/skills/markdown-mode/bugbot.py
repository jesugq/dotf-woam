#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
from pathlib import Path

from subagent import resolve_model


def _git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
    )
    return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()


def find_repo(cwd):
    p = Path(cwd).expanduser().resolve()
    rc, out, _ = _git(p, "rev-parse", "--show-toplevel")
    if rc == 0 and out:
        return Path(out).resolve()
    if p.is_dir():
        candidates = []
        for child in sorted(p.iterdir()):
            if child.is_dir() and (child / ".git").exists():
                rc2, status, _ = _git(child, "status", "--porcelain")
                candidates.append((bool(rc2 == 0 and status), child.resolve()))
        if candidates:
            dirty = [c for has_chg, c in candidates if has_chg]
            if len(dirty) == 1:
                return dirty[0]
            if len(candidates) == 1:
                return candidates[0][1]
    return None


def detect_default_branch(repo):
    rc, out, _ = _git(repo, "symbolic-ref", "refs/remotes/origin/HEAD")
    if rc == 0 and out:
        return out.rsplit("/", 1)[-1]
    for cand in ("main", "master"):
        rc, _, _ = _git(repo, "rev-parse", "--verify", cand)
        if rc == 0:
            return cand
    return None


def check_has_diff(repo, diff_mode, compare_base):
    if diff_mode == "uncommitted changes":
        rc, out, _ = _git(repo, "status", "--porcelain")
        return bool(rc == 0 and out)
    has_branch = False
    if compare_base:
        rc, out, _ = _git(repo, "diff", f"{compare_base}...HEAD", "--stat")
        has_branch = bool(rc == 0 and out)
    rc2, status, _ = _git(repo, "status", "--porcelain")
    return has_branch or bool(rc2 == 0 and status)


def prepare(
    cwd=".",
    diff="branch",
    base=None,
    target=None,
    parent_model=None,
    available=None,
    instructions=None,
    rt=None,
):
    repo = find_repo(cwd)
    if repo is None:
        return {"ok": False, "blocker": f"no git repository found at {cwd}"}

    if target:
        rc, _, err = _git(repo, "checkout", target)
        if rc != 0:
            return {"ok": False, "repo_path": str(repo), "blocker": err or f"failed to checkout {target}"}

    diff_label = "uncommitted changes" if diff in ("uncommitted", "uncommitted changes") else "branch changes"
    default_branch = detect_default_branch(repo)
    include_base = bool(
        diff_label == "branch changes"
        and base
        and default_branch
        and base != default_branch
    )
    compare_base = base or default_branch
    has_diff = check_has_diff(repo, diff_label, compare_base)

    model_info = None
    if parent_model:
        model_info = resolve_model(parent_model, available=available, rt=rt)

    lines = [
        f"Full Repository Path: {repo}",
        f"Diff: {diff_label}",
    ]
    if include_base:
        lines.append(f"Base Branch: {base}")
    if instructions:
        lines.append(f"Custom Instructions: {instructions}")

    return {
        "ok": True,
        "repo_path": str(repo),
        "diff": diff_label,
        "default_branch": default_branch,
        "base_branch": base if include_base else None,
        "has_diff": has_diff,
        "model": model_info,
        "prompt": "\n".join(lines),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bugbot.py")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--diff", default="branch")
    parser.add_argument("--base", default=None)
    parser.add_argument("--target", default=None)
    parser.add_argument("--parent-model", default=None)
    parser.add_argument("--available", default="")
    parser.add_argument("--instructions", default=None)
    parser.add_argument("--runtime", dest="rt", default=None)
    args = parser.parse_args(argv)

    avail = [s.strip() for s in args.available.split(",") if s.strip()] or None
    res = prepare(
        cwd=args.cwd,
        diff=args.diff,
        base=args.base,
        target=args.target,
        parent_model=args.parent_model,
        available=avail,
        instructions=args.instructions,
        rt=args.rt,
    )
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
