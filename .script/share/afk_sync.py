"""Frame clock and pointer exit shared by the afk panes.

The wallpaper and the thinking pane both sleep to the same monotonic
grid, so a 120 fps frame starts on the same instant in each process.
Mode 2026 holds each pane's writes until the terminal can present them
together. The pointer watch is the macOS exit: a real move starts the
camera, closes the thinking pane, and signals the wallpaper.
"""

import os
import signal
import subprocess
import sys
import time

TARGET_FPS = 120
SYNC_ON = "\033[?2026h"
SYNC_OFF = "\033[?2026l"

# One Quartz point. The animation starts from the keyboard, so any real
# pointer travel means the machine is back in use.
MOVE = 1


class FrameClock:
    """Sleep until the next 120 Hz boundary on the system monotonic clock."""

    def __init__(self, fps=TARGET_FPS):
        self.period = 1.0 / fps

    def wait(self):
        now = time.monotonic()
        delay = (int(now / self.period) + 1) * self.period - now
        if delay > 0:
            time.sleep(delay)


def end_session(pane, pid):
    """Record, then tear the afk window down.

    q never reaches this function, and neither does lock. A pointer exit
    is someone who did not dismiss the screen on purpose, so record them
    for two minutes. Wait until the camera is open. It leaves this session
    and keeps recording after the window is gone.
    """
    subprocess.run(
        [os.path.expanduser("~/.script/mouse/cam.py"), "start", "120"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Close the thinking split first. The shell then exits, the afk
    # window is destroyed, and tmux selects the previous window.
    if pane:
        subprocess.run(
            ["tmux", "kill-pane", "-t", pane],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.kill(pid, sig)
        except OSError:
            return
        deadline = time.monotonic() + 0.2
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except OSError:
                return
            time.sleep(0.02)


class PointerWatch:
    """Quartz pointer and lock state. macOS only."""

    def __init__(self):
        if sys.platform != "darwin":
            raise RuntimeError("pointer watch is macOS only")
        import ctypes

        core = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")

        class CGPoint(ctypes.Structure):
            _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]

        core.CGEventCreate.restype = ctypes.c_void_p
        core.CGEventCreate.argtypes = [ctypes.c_void_p]
        core.CGEventGetLocation.restype = CGPoint
        core.CGEventGetLocation.argtypes = [ctypes.c_void_p]
        core.CGSessionCopyCurrentDictionary.restype = ctypes.c_void_p
        core.CGSessionCopyCurrentDictionary.argtypes = []
        core.CFStringCreateWithCString.restype = ctypes.c_void_p
        core.CFStringCreateWithCString.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_uint32,
        ]
        core.CFDictionaryGetValue.restype = ctypes.c_void_p
        core.CFDictionaryGetValue.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        core.CFBooleanGetValue.restype = ctypes.c_bool
        core.CFBooleanGetValue.argtypes = [ctypes.c_void_p]
        core.CFRelease.restype = None
        core.CFRelease.argtypes = [ctypes.c_void_p]
        self._core = core
        self._point_type = CGPoint
        # Absent while the session is open. True after lock, including lid close.
        self._locked_key = core.CFStringCreateWithCString(
            None, b"CGSSessionScreenIsLocked", 0x08000100
        )
        self.origin = None

    def point(self):
        event = self._core.CGEventCreate(None)
        if not event:
            return None
        location = self._core.CGEventGetLocation(event)
        self._core.CFRelease(event)
        return location.x, location.y

    def locked(self):
        session = self._core.CGSessionCopyCurrentDictionary()
        if not session:
            return False
        value = self._core.CFDictionaryGetValue(session, self._locked_key)
        is_locked = bool(value and self._core.CFBooleanGetValue(value))
        self._core.CFRelease(session)
        return is_locked

    def capture(self):
        while self.origin is None:
            self.origin = self.point()
            if self.origin is None:
                time.sleep(0.05)

    def poll(self):
        """Return 'lock', 'move', or None.

        Lock ends the watch without recording. Wake-from-lock moves the
        pointer, and that is the owner, not an unattended session.
        """
        if self.locked():
            return "lock"
        current = self.point()
        if current is None or self.origin is None:
            return None
        dx = abs(current[0] - self.origin[0])
        dy = abs(current[1] - self.origin[1])
        if dx < MOVE and dy < MOVE:
            return None
        if self.locked():
            return "lock"
        return "move"
