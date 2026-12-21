"""Host gates the afk launcher imports as a library.

tmux must own the session and must pass APC through. The kitty graphics
query must return OK before the emoji pane starts. macOS also needs
camera access, because a pointer exit records video. Wezterm skips the
emoji pane. That host runs drift instead.
"""

import os
import subprocess
import sys
import termios
import time
import tty
from pathlib import Path

CAM = Path(__file__).resolve().parents[1] / "mouse" / "cam.py"
# a=q is the probe. q=0 asks for a reply. DA follows so a silent host
# still ends the wait. Kitty documents this pair.
QUERY = b"\033_Gi=31,s=1,v=1,a=q,q=0,t=d,f=24;AAAA\033\\"
DA = b"\033[c"
QUERY_WAIT = 0.5


def _wezterm_name(value):
    return value.lower() == "wezterm"


def _tmux_environment(name):
    if not os.environ.get("TMUX"):
        return ""
    try:
        text = subprocess.check_output(
            ["tmux", "show-environment", name],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""
    if text.startswith("-"):
        return ""
    _, _, value = text.partition("=")
    return value


def wezterm_host():
    # tmux sets TERM_PROGRAM=tmux in every pane. The session still keeps
    # the outer host. Do not read the global table. That table is the
    # first client, not this attach.
    if _wezterm_name(os.environ.get("TERM_PROGRAM", "")):
        return True
    if _wezterm_name(_tmux_environment("TERM_PROGRAM")):
        return True
    for key in ("WEZTERM_PANE", "WEZTERM_UNIX_SOCKET", "WEZTERM_EXECUTABLE"):
        if os.environ.get(key) or _tmux_environment(key):
            return True
    return False


def tmux_session():
    if not os.environ.get("TMUX"):
        return False
    try:
        text = subprocess.check_output(
            ["tmux", "show-options", "-gv", "allow-passthrough"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return False
    return text in {"on", "all"}


def _passthrough(blob):
    if not os.environ.get("TMUX"):
        return blob
    return b"\033Ptmux;" + blob.replace(b"\033", b"\033\033") + b"\033\\"


def kitty_graphics():
    try:
        fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
    except OSError:
        return False
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd, when=termios.TCSANOW)
        attrs = termios.tcgetattr(fd)
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        os.write(fd, _passthrough(QUERY + DA))
        deadline = time.monotonic() + QUERY_WAIT
        buf = b""
        while time.monotonic() < deadline:
            chunk = os.read(fd, 256)
            if chunk:
                buf += chunk
                if b";OK" in buf:
                    return True
                if b"ERROR" in buf and b"\033_G" in buf:
                    return False
                if b"\033[?" in buf and buf.rstrip().endswith(b"c"):
                    return False
            else:
                time.sleep(0.02)
        return False
    except OSError:
        return False
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, old)
        os.close(fd)


def camera_permission():
    if sys.platform != "darwin":
        return True
    result = subprocess.run([sys.executable, str(CAM), "authorize"])
    return result.returncode == 0
