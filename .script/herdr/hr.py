#!/usr/bin/env python3

"""Configure a Herdr workspace and tmux window title before attaching."""

import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
import time


def run_herdr(*args):
    p = subprocess.run(
        ["herdr", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return None


def rename_tmux_window(label):
    if not os.environ.get("TMUX"):
        return
    short = re.sub(r"[^a-zA-Z0-9]", "", label)[:4].lower() or label[:4].lower()
    win_name = f"{short}-hr"
    tmux_cmd = ["tmux", "rename-window"]
    if os.environ.get("TMUX_PANE"):
        tmux_cmd.extend(["-t", os.environ["TMUX_PANE"]])
    tmux_cmd.append(win_name)
    subprocess.run(tmux_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ensure_server(cwd):
    ws_data = run_herdr("workspace", "list")
    if ws_data is not None:
        return ws_data, False

    subprocess.Popen(
        ["herdr", "server"],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    for _ in range(50):
        ws_data = run_herdr("workspace", "list")
        if ws_data is not None:
            return ws_data, True
        time.sleep(0.1)
    return None, True


def adopt_initial_workspace(ws_data, cwd_real, label):
    workspaces = ws_data.get("result", {}).get("workspaces", [])
    if len(workspaces) != 1:
        return None, None

    w0 = workspaces[0]
    w0_id = w0.get("workspace_id")
    tabs_data = run_herdr("tab", "list", "--workspace", w0_id)
    tabs = tabs_data.get("result", {}).get("tabs", []) if tabs_data else []
    panes_data = run_herdr("pane", "list", "--workspace", w0_id)
    panes = panes_data.get("result", {}).get("panes", []) if panes_data else []
    if (
        len(tabs) == 1
        and tabs[0].get("label") == "1"
        and len(panes) == 1
        and os.path.realpath(panes[0].get("cwd", "")) == cwd_real
    ):
        if w0.get("label") != label:
            run_herdr("workspace", "rename", w0_id, label)
        return w0_id, tabs[0].get("tab_id")

    return None, None


def main(argv):
    if len(argv) < 2 or argv[1] not in ("new", "set"):
        print("Usage: hr.py <new|set> [cwd] [label] [areas]", file=sys.stderr)
        return 1

    mode = argv[1]
    cwd_arg = argv[2] if len(argv) > 2 and argv[2] else os.getcwd()
    label_arg = argv[3] if len(argv) > 3 else ""
    areas_arg = argv[4] if len(argv) > 4 else ""

    cwd = os.path.abspath(os.path.expanduser(cwd_arg))
    cwd_real = os.path.realpath(cwd)
    label = label_arg or os.path.basename(cwd.rstrip(os.sep)) or cwd
    areas = os.path.abspath(os.path.expanduser(areas_arg)) if areas_arg else ""

    rename_tmux_window(label)

    lock_path = os.path.join(tempfile.gettempdir(), f"herdr-hr-{os.getuid()}.lock")
    with open(lock_path, "w") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)

        ws_data, started_server = ensure_server(cwd)
        if ws_data is None:
            return 0

        workspaces = ws_data.get("result", {}).get("workspaces", [])
        wid = None
        ai_tab_id = None

        if started_server:
            wid, ai_tab_id = adopt_initial_workspace(ws_data, cwd_real, label)

        old_ids = []
        if mode == "set":
            old_ids = [
                w.get("workspace_id")
                for w in workspaces
                if w.get("label") == label and w.get("workspace_id") and w.get("workspace_id") != wid
            ]

        if wid is None:
            created = run_herdr("workspace", "create", "--cwd", cwd, "--label", label, "--focus")
            if not created:
                return 0
            res = created.get("result", {})
            wid = res.get("workspace", {}).get("workspace_id")
            ai_tab_id = res.get("tab", {}).get("tab_id")

        if ai_tab_id:
            run_herdr("tab", "rename", ai_tab_id, "ai")

        if wid and areas:
            run_herdr(
                "tab", "create", "--workspace", wid, "--cwd", areas, "--label", "yz", "--no-focus"
            )

        if old_ids:
            for old_id in old_ids:
                run_herdr("workspace", "close", old_id)
            if wid:
                run_herdr("workspace", "focus", wid)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
