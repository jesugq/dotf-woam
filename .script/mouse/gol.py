#!/usr/bin/env python3

"""Watch the pointer on the shared 120 Hz clock and end the afk session."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "share"))

from afk_sync import FrameClock, PointerWatch, end_session


def main():
    pid = int(sys.argv[1])
    pane = sys.argv[2] if len(sys.argv) > 2 else ""
    watch = PointerWatch()
    watch.capture()
    clock = FrameClock()
    while True:
        clock.wait()
        event = watch.poll()
        if event == "lock":
            raise SystemExit(0)
        if event == "move":
            end_session(pane, pid)
            raise SystemExit(0)


if __name__ == "__main__":
    main()
