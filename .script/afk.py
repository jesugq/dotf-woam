#!/usr/bin/env python3

"""Start the afk panes after the host is known to be compatible.

Ghostty and Kitty run the emoji pane. Wezterm runs drift. tmux must own
the session. Camera access is required on macOS. The emoji path also
needs a kitty graphics reply.
"""

import os
import random
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "share"))

from surface import camera_permission, kitty_graphics, tmux_session, wezterm_host

ROOT = Path(__file__).resolve().parent
THINK = ROOT / "think"
MESSAGES = THINK / "actioning.txt"
NAMES = THINK / "teammates.txt"
REASONING = THINK / "reasoning.txt"
PROTIPS = THINK / "protiping.txt"
EMOJI = ROOT / "emoji" / "emoji.py"
THINKING = THINK / "thinking_base.py"
GOL = ROOT / "mouse" / "gol.py"
SCENES = (
    "waveform",
    "constellation",
    "rain",
    "particles",
    "pipes",
    "orrery",
    "starfield",
    "dvd",
    "boids",
    "bonsai",
)
THEMES = ("cosmic", "dracula", "catppuccin", "gruvbox", "mono", "rosepine")


def fail(message):
    sys.stderr.write(f"afk: {message}\n")
    raise SystemExit(1)


def require_files():
    for path in (MESSAGES, NAMES, REASONING, PROTIPS):
        if not path.is_file():
            fail(f"{path}: No such file or directory")
        if path.stat().st_size == 0:
            fail(f"{path}: file is empty")


def require_tmux():
    if not tmux_session():
        if not os.environ.get("TMUX"):
            fail("start afk inside a tmux session")
        fail("tmux allow-passthrough is off")


def require_graphics():
    if not kitty_graphics():
        fail("terminal does not support the kitty graphics protocol")


def require_camera():
    if not camera_permission():
        fail("camera access denied")


def pane_tmux_side(side, argv):
    if side == "left":
        flags = ["-h", "-b", "-l", "33%", "-P", "-F", "#{pane_id}"]
    elif side == "right":
        flags = ["-h", "-l", "33%", "-P", "-F", "#{pane_id}"]
    else:
        raise SystemExit(2)
    command = " ".join(shlex.quote(str(part)) for part in argv)
    pane = subprocess.check_output(
        ["tmux", "split-window", *flags, command],
        text=True,
    ).strip()
    subprocess.run(["tmux", "select-pane", "-t", pane], check=False)
    return pane


def drift_argv():
    binary = shutil.which("drift")
    if binary is None:
        fail("drift: command not found")
    scenes = list(SCENES)
    random.shuffle(scenes)
    theme = random.choice(THEMES)
    return [
        binary,
        "--scene",
        ",".join(scenes),
        "--theme",
        theme,
        "--duration",
        "10",
        "--fps",
        "120",
    ]


def main_argv():
    if wezterm_host():
        return drift_argv()
    require_graphics()
    return [sys.executable, str(EMOJI)]


def run_linux(argv):
    raise SystemExit(subprocess.call(argv))


def run_macos(argv, pane):
    main_pane = subprocess.Popen(argv)
    poll = subprocess.Popen(
        [sys.executable, str(GOL), str(main_pane.pid), pane],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    main_pane.wait()
    poll.terminate()
    try:
        poll.wait(timeout=0.4)
    except subprocess.TimeoutExpired:
        poll.kill()
        poll.wait()


def main():
    require_tmux()
    require_camera()
    require_files()
    side = random.choice(("left", "right"))
    pane = pane_tmux_side(
        side,
        [THINKING, MESSAGES, NAMES, REASONING, PROTIPS],
    )
    argv = main_argv()
    if not sys.platform.startswith("darwin"):
        run_linux(argv)
        return
    run_macos(argv, pane)


if __name__ == "__main__":
    main()
