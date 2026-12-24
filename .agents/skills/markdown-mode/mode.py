#!/usr/bin/env python3
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from registry import get_skill, normalize_skill, resolve_root
from session import first_local_date, session_counts, session_id
import importlib.util


def _load_time_mod():
    p = Path(__file__).resolve().with_name("time.py")
    spec = importlib.util.spec_from_file_location("markdown_mode_time", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


time_mod = _load_time_mod()

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
SLUG = re.compile(r"(\d{4}-\d{2}-\d{2})_([A-Za-z0-9][A-Za-z0-9_-]*)")
H1_RE = re.compile(r"^#\s+([0-9]{2}|[A-Z]{2}|Bugbot)(?:\s+(.*))?$")
FENCE_RE = re.compile(r"^(`{3,}|~{3,})")


def state_path(cid=None):
    cid = session_id() if cid is None else cid
    if not re.fullmatch(r"[A-Za-z0-9_-]+", cid or ""):
        return None
    d = Path.home() / ".local/state/markdown-mode/sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{cid}.json"


def load_state(cid=None):
    p = state_path(cid)
    if p is None or not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(errors="replace"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(data, cid=None):
    p = state_path(cid)
    if p is None:
        return
    p.write_text(json.dumps(data, indent=2) + "\n")


def clock(ms):
    dt = datetime.fromtimestamp(ms / 1000, timezone.utc)
    return f"{dt.strftime('%b')} {dt.day}, {dt.strftime('%I:%M %p')}"


def is_nn(path):
    name = path.name
    return (
        path.is_file()
        and len(name) == 5
        and name[:2].isdigit()
        and name[2:] == ".md"
    )


def named(d, name):
    if name in ("-", "", None):
        return True
    if name == "NN":
        return any(is_nn(p) for p in d.iterdir())
    return (d / name).is_file()


def calendar_date(s):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or ""):
        return None
    try:
        datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        return None
    return s


def safe_name(s):
    if s in ("-", "", None):
        return None
    s = "_".join(s.split())
    if not NAME.fullmatch(s):
        return None
    return s


def folder_named(root, s):
    if not s or s == "-" or "/" in s or s.startswith("~") or s.startswith("."):
        return None
    m = SLUG.fullmatch(s)
    if not m or not calendar_date(m.group(1)):
        return None
    d = root / s
    if not d.is_dir():
        return None
    return d


def parse_sections(text):
    sections = []
    cur_key = None
    cur_title = ""
    cur_lines = []
    fence_char = None
    fence_len = 0

    for line in (text or "").splitlines():
        fm = FENCE_RE.match(line)
        if fm:
            marker = fm.group(1)
            if fence_char is None:
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                fence_char = None
                fence_len = 0
        if fence_char is None:
            hm = H1_RE.match(line)
            if hm:
                if cur_key is not None:
                    sections.append([cur_key, cur_title, "\n".join(cur_lines).strip()])
                cur_key = hm.group(1)
                cur_title = (hm.group(2) or "").strip()
                cur_lines = []
                continue
        if cur_key is not None:
            cur_lines.append(line)

    if cur_key is not None:
        sections.append([cur_key, cur_title, "\n".join(cur_lines).strip()])
    return sections


def snapshot_dir(d):
    files = {}
    headings = {}
    if not d or not d.is_dir():
        return {"files": files, "headings": headings}
    for p in sorted(d.iterdir()):
        if not p.is_file() or p.suffix != ".md":
            continue
        raw = p.read_bytes()
        if is_nn(p):
            files[p.name[:2]] = hashlib.sha256(raw).hexdigest()
        else:
            headings[p.name] = parse_sections(raw.decode("utf-8", errors="replace"))
    return {"files": files, "headings": headings}


def diff_headings(before, after):
    before_list = list(before or [])
    after_list = list(after or [])
    used = set()
    unchanged_after = set()

    # Pass 1: exact (title, body) match (catches unchanged and pure number shifts)
    for ai, (ak, at, ab) in enumerate(after_list):
        for bi, (bk, bt, bb) in enumerate(before_list):
            if bi in used:
                continue
            if at == bt and ab == bb and (at != "" or ak == bk):
                used.add(bi)
                unchanged_after.add(ai)
                break

    # Pass 2: match remaining by non-empty title, or by key when title is empty
    edited_after = {}
    for ai, (ak, at, ab) in enumerate(after_list):
        if ai in unchanged_after:
            continue
        for bi, (bk, bt, bb) in enumerate(before_list):
            if bi in used:
                continue
            if (at and at == bt) or (not at and not bt and ak == bk):
                used.add(bi)
                edited_after[ai] = ak
                break

    # Pass 3: match remaining by same key (title reworded in place)
    for ai, (ak, at, ab) in enumerate(after_list):
        if ai in unchanged_after or ai in edited_after:
            continue
        for bi, (bk, bt, bb) in enumerate(before_list):
            if bi in used:
                continue
            if ak == bk:
                used.add(bi)
                edited_after[ai] = ak
                break

    edits = []
    makes = []
    for ai, (ak, at, ab) in enumerate(after_list):
        if ai in unchanged_after:
            continue
        if ai in edited_after:
            edits.append(ak)
        else:
            makes.append(ak)
    return edits, makes


def diff_files(before_files, after_files):
    before_files = before_files or {}
    after_files = after_files or {}
    edits = []
    makes = []
    for key in sorted(after_files):
        if key not in before_files:
            makes.append(key)
        elif before_files[key] != after_files[key]:
            edits.append(key)
    return edits, makes


def prepend_call(d, live):
    path = d / "TIMESTAMPS"
    prev = path.read_text(errors="replace") if path.is_file() else ""
    name = d.name
    lines = prev.splitlines()
    if lines and lines[0] == name:
        body = lines[1:]
    else:
        body = lines
    body.insert(0, live)
    text = name + "\n" + "\n".join(body) + "\n"
    path.write_text(text)
    return sum(1 for line in body if line.strip())


def format_ack(shown, stamps, row, skill, folder_name, edits, makes):
    noun = "Files" if skill["sect"] == "file" else "Headings"
    lines = [
        f"[user] Prompts {shown} | Timestamps {stamps}",
        f"[time] {row}",
    ]
    if edits:
        lines.append(f"[edit] {noun} {', '.join(edits)}")
    if makes:
        lines.append(f"[make] {noun} {', '.join(makes)}")
    lines.append(f"[sdlc] {skill['prev']} -> {skill['curr']} -> {skill['next']}")
    lines.append(f"[name] {folder_name}")
    return "\n".join(lines)


def refuse(cid=None):
    time_mod.clear(cid)
    st = load_state(cid)
    if st.get("snap_open"):
        st["snap_open"] = False
        st.pop("snap", None)
        save_state(st, cid)
    print("refused")
    return 1


def cmd_begin(args):
    cid = session_id()
    print(time_mod.begin(cid))
    skill_name = normalize_skill(args[0]) if args else None
    st = load_state(cid)
    if not skill_name:
        skill_name = normalize_skill(st.get("skill"))
    skill = get_skill(skill_name) if skill_name else None

    d = Path(st["dir"]) if st.get("dir") else None
    if d and d.is_dir():
        if not st.get("snap_open"):
            st["snap"] = snapshot_dir(d)
            st["snap_open"] = True
            save_state(st, cid)
        print(f"dir: {d.resolve()}")
        if skill and skill["file"]:
            print(f"file: {(d / skill['file']).resolve()}")
    if skill:
        print(f"skill: {skill_name}")
        print(f"verbs: {' | '.join(skill['verbs'])}")
        print(f"use: {' | '.join(skill['use']) if skill['use'] else '-'}")
    return 0


def cmd_cancel():
    cid = session_id()
    print(time_mod.cancel(cid))
    st = load_state(cid)
    if st.get("snap_open"):
        st["snap_open"] = False
        st.pop("snap", None)
        save_state(st, cid)
    return 0


def _parse_finish_flags(rest):
    opts = {"dir": None, "date": None, "use": None, "edit": None, "make": None}
    pos = []
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok in ("--dir", "--date", "--use", "--edit", "--make") and i + 1 < len(rest):
            opts[tok[2:]] = rest[i + 1]
            i += 2
        else:
            pos.append(tok)
            i += 1
    return opts, pos


def cmd_finish(args):
    cid = session_id()
    if not cid or len(args) < 2:
        return refuse(cid)

    skill_name = normalize_skill(args[0])
    skill = get_skill(skill_name)
    if not skill:
        return refuse(cid)

    kind = args[1]
    if kind not in ("new", "load", "next", "use", "count"):
        return refuse(cid)
    if kind != "count" and kind not in skill["verbs"]:
        return refuse(cid)

    opts, pos = _parse_finish_flags(args[2:])
    root = resolve_root(skill["root"])
    st = load_state(cid)

    if kind == "use":
        if not skill["use"]:
            return refuse(cid)
        used = opts["use"] or (pos[0] if pos else None)
        if used is not None and used.lstrip("/@") not in skill["use"]:
            return refuse(cid)

    if kind == "new":
        raw_name = " ".join(pos).strip()
        name = safe_name(raw_name)
        stamp = calendar_date(opts["date"]) if opts["date"] else calendar_date(first_local_date(cid))
        if not name or not stamp:
            return refuse(cid)
        dest = root / f"{stamp}_{name}"
        if dest.exists():
            return refuse(cid)
        dest.mkdir(parents=True, exist_ok=True)
        d = dest
        edits, makes = [], []
    elif kind == "load":
        if len(pos) != 1:
            return refuse(cid)
        d = folder_named(root, pos[0])
        if d is None or not named(d, skill["load"]):
            return refuse(cid)
        edits, makes = [], []
    else:
        # next, use, or count
        folder_token = opts["dir"] or st.get("name")
        if not folder_token:
            return refuse(cid)
        d = folder_named(root, folder_token)
        if d is None:
            return refuse(cid)
        if st.get("dir") and not opts["dir"]:
            if Path(st["dir"]).resolve() != d.resolve():
                return refuse(cid)
        if kind in ("next", "use") and not named(d, skill["need"]):
            return refuse(cid)

        cur_snap = snapshot_dir(d)
        prev_snap = st.get("snap") if st.get("snap_open") else None
        if opts["edit"] is not None or opts["make"] is not None:
            edits = [x.strip() for x in (opts["edit"] or "").split(",") if x.strip()]
            makes = [x.strip() for x in (opts["make"] or "").split(",") if x.strip()]
        elif skill["sect"] == "file":
            before_files = (prev_snap or {}).get("files", {})
            edits, makes = diff_files(before_files, cur_snap["files"])
        else:
            fname = skill["file"]
            before_h = (prev_snap or {}).get("headings", {}).get(fname, [])
            after_h = cur_snap["headings"].get(fname, [])
            edits, makes = diff_headings(before_h, after_h)

    current_ms, users = session_counts(cid)
    shown = users if users else 1
    live = clock(current_ms) if current_ms is not None else "none"
    span_str = time_mod.span(True, cid)
    row = f"{live} | {span_str}"
    stamps = prepend_call(d, row)

    save_state(
        {
            "dir": str(d.resolve()),
            "name": d.name,
            "root": skill["root"],
            "skill": skill_name,
            "snap_open": False,
        },
        cid,
    )

    print(format_ack(shown, stamps, row, skill, d.name, edits, makes))
    return 0


def cmd_legacy(argv):
    cid = session_id()
    try:
        kind, root_s, date, dir_s, load, need = argv[1:7]
    except ValueError:
        return refuse(cid)

    root = resolve_root(root_s)

    def _finish_legacy(d):
        if not cid:
            return refuse(cid)
        d.mkdir(parents=True, exist_ok=True)
        current_ms, users = session_counts(cid)
        shown = users if users else 1
        live = clock(current_ms) if current_ms is not None else "none"
        row = f"{live} | {time_mod.span(False, cid)}"
        stamps = prepend_call(d, row)
        print("ok")
        print(d.name)
        print(row)
        print(f"Prompts {shown} | Timestamps {stamps}")
        print(str(d.resolve()))
        return 0

    if not cid:
        return refuse(cid)
    if kind == "new":
        name = safe_name(dir_s)
        stamp = calendar_date(date)
        if not name or not stamp:
            return refuse(cid)
        dest = root / f"{stamp}_{name}"
        if dest.exists():
            return refuse(cid)
        return _finish_legacy(dest)
    if kind == "count":
        d = folder_named(root, dir_s)
        return _finish_legacy(d) if d is not None else refuse(cid)
    if kind == "load":
        d = folder_named(root, dir_s)
        return _finish_legacy(d) if d is not None and named(d, load) else refuse(cid)
    if kind == "next":
        d = folder_named(root, dir_s)
        return _finish_legacy(d) if d is not None and named(d, need) else refuse(cid)
    return refuse(cid)


def main(argv=None):
    argv = sys.argv if argv is None else argv
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "begin":
        return cmd_begin(argv[2:])
    if cmd == "finish":
        return cmd_finish(argv[2:])
    if cmd == "cancel":
        return cmd_cancel()
    if len(argv) == 7 and cmd in ("new", "load", "next", "count"):
        return cmd_legacy(argv)
    return refuse()


if __name__ == "__main__":
    raise SystemExit(main())
