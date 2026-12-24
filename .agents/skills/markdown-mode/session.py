#!/usr/bin/env python3
import json, os, re, sqlite3, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def session_id():
    return (
        os.environ.get("CURSOR_CONVERSATION_ID")
        or os.environ.get("OPENCODE_SESSION_ID")
        or ""
    )


def runtime():
    if os.environ.get("CURSOR_CONVERSATION_ID") or os.environ.get("AGENT_TRANSCRIPTS"):
        return "cursor"
    if os.environ.get("OPENCODE_SESSION_ID"):
        return "opencode"
    return "unknown"


def _text_of(content):
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    parts = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text") or "")
    return "\n".join(parts)


def _message_ms(text):
    m = re.search(
        r"([A-Z][a-z]{2} \d{1,2}, \d{4}, \d{1,2}:\d{2} [AP]M) \(UTC([+-]\d+)\)",
        text,
    )
    if not m:
        return None
    try:
        dt = datetime.strptime(m.group(1), "%b %d, %Y, %I:%M %p")
        offset = int(m.group(2))
    except ValueError:
        return None
    dt = dt.replace(tzinfo=timezone(timedelta(hours=offset)))
    return int(dt.timestamp() * 1000)


def _cursor_counts(cid, trans):
    stamps = []
    p = Path(trans) / cid / f"{cid}.jsonl" if cid and trans else None
    if p and p.is_file():
        for line in p.read_text(errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get("role") != "user":
                continue
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else {}
            stamps.append(_message_ms(_text_of(msg.get("content"))))
    current = stamps[-1] if stamps else None
    return current, len(stamps)


def _opencode_db_path():
    env_db = os.environ.get("OPENCODE_DB")
    if env_db:
        return Path(env_db).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg).expanduser() / "opencode" / "opencode.db"
    return Path.home() / ".local" / "share" / "opencode" / "opencode.db"


def _opencode_counts(cid):
    if not cid:
        return None, 0
    db = _opencode_db_path()
    if not db.is_file():
        return None, 0
    try:
        uri = f"{db.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=1.0)
        try:
            rows = conn.execute(
                "SELECT time_created FROM session_message "
                "WHERE session_id = ? AND type = 'user' ORDER BY seq ASC",
                (cid,),
            ).fetchall()
        finally:
            conn.close()
    except Exception:
        return None, 0
    stamps = [r[0] for r in rows if isinstance(r[0], (int, float))]
    current = int(stamps[-1]) if stamps else None
    return current, len(rows)


def session_counts(cid=None):
    cid = session_id() if cid is None else cid
    if not cid:
        return None, 0
    trans = os.environ.get("AGENT_TRANSCRIPTS") or ""
    if os.environ.get("CURSOR_CONVERSATION_ID") or trans:
        return _cursor_counts(cid, trans)
    if os.environ.get("OPENCODE_SESSION_ID"):
        return _opencode_counts(cid)
    return None, 0


def _message_local_date(text):
    m = re.search(
        r"([A-Z][a-z]{2} \d{1,2}, \d{4}), \d{1,2}:\d{2} [AP]M \(UTC[+-]\d+\)",
        text,
    )
    if not m:
        return None
    try:
        dt = datetime.strptime(m.group(1), "%b %d, %Y")
    except ValueError:
        return None
    return dt.strftime("%Y-%m-%d")


def _cursor_first_local_date(cid, trans):
    p = Path(trans) / cid / f"{cid}.jsonl" if cid and trans else None
    if p and p.is_file():
        for line in p.read_text(errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get("role") != "user":
                continue
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else {}
            d = _message_local_date(_text_of(msg.get("content")))
            if d:
                return d
    return None


def _opencode_first_local_date(cid):
    if not cid:
        return None
    db = _opencode_db_path()
    if not db.is_file():
        return None
    try:
        uri = f"{db.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=1.0)
        try:
            row = conn.execute(
                "SELECT time_created FROM session_message "
                "WHERE session_id = ? AND type = 'user' ORDER BY seq ASC LIMIT 1",
                (cid,),
            ).fetchone()
        finally:
            conn.close()
    except Exception:
        return None
    if row and isinstance(row[0], (int, float)):
        return datetime.fromtimestamp(row[0] / 1000).astimezone().strftime("%Y-%m-%d")
    return None


def first_local_date(cid=None):
    cid = session_id() if cid is None else cid
    rt = runtime()
    d = None
    if cid and rt == "cursor":
        d = _cursor_first_local_date(cid, os.environ.get("AGENT_TRANSCRIPTS") or "")
    elif cid and rt == "opencode":
        d = _opencode_first_local_date(cid)
    return d or datetime.now().astimezone().strftime("%Y-%m-%d")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "id":
        print(session_id())
    elif cmd == "runtime":
        print(runtime())
    elif cmd == "date":
        print(first_local_date())
    elif cmd == "counts":
        ms, count = session_counts()
        print(f"{ms if ms is not None else 'none'} {count}")
    else:
        print("refused")
