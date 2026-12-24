#!/usr/bin/env python3
import re, sys, time
from pathlib import Path

from session import session_id

def timer_path(cid=None):
    cid = session_id() if cid is None else cid
    if not re.fullmatch(r"[A-Za-z0-9_-]+", cid or ""):
        return None
    d = Path.home() / ".local/state/markdown-mode/timers"
    d.mkdir(parents=True, exist_ok=True)
    return d / cid

def format_span(secs):
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m {s:02d}s"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"

def span(unlink, cid=None):
    p = timer_path(cid)
    if p is None or not p.is_file():
        return "n/a"
    raw = p.read_text(errors="replace").strip()
    if unlink:
        p.unlink()
    try:
        start = float(raw)
    except ValueError:
        return "n/a"
    secs = max(0, int(time.time() - start))
    return format_span(secs)

def begin(cid=None):
    p = timer_path(cid)
    if p is not None and not p.is_file():
        p.write_text(f"{time.time():.3f}\n")
    return "timer"

def cancel(cid=None):
    p = timer_path(cid)
    if p is not None and p.is_file():
        p.unlink()
    return "timer"

def clear(cid=None):
    p = timer_path(cid)
    if p is not None and p.is_file():
        p.unlink()

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "begin":
        print(begin())
    elif cmd == "cancel":
        print(cancel())
    elif cmd == "stop":
        print(span(True))
    elif cmd == "peek":
        print(span(False))
    elif cmd == "clear":
        clear()
    else:
        print("refused")
