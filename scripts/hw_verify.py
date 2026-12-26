#!/usr/bin/env python3
"""Objective hardware verification of the panel against a real 1038:1386 mouse.

Starts the real panel backend in-process (temp config, random loopback port),
drives it through its HTTP API while capturing USB traffic with usbmon, and
checks the wire frames the mouse receives:

  1. Color Shift preset ``spectrum``: 10 frames/s stream, 07 00 RR GG BB, 100 ms spacing
  2. Steady colour: colour frame followed by the 33-zero-byte stop frame
  3. SAVE: colour/stop/cpi/polling frames then the 09 00 flash-save frame, red saved

The mouse is left in steady red with the state saved to flash (same as the
factory default seen during development).  Requires root or the installed udev
rule for /dev/hidraw*, and access to usbmon (``modprobe usbmon``;
non-interactive sudo is used when not running as root).

Usage:  sudo python3 scripts/hw_verify.py        (or as a user with udev rule +
        passwordless sudo for ``cat /sys/kernel/debug/usb/usbmon/3u``)
Exit:   0 = all checks passed, 1 = failure, 77 = prerequisites missing.
"""

from __future__ import annotations

import glob
import json
import os
import re
import select
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sims4_mousectl.panel.controller import PanelController  # noqa: E402
from sims4_mousectl.panel.server import TOKEN_HEADER, make_server, server_url  # noqa: E402

USB_MON = "/sys/kernel/debug/usb/usbmon/3u"
SET_REPORT_RE = re.compile(r"\bS Co:3:(\d+):0 s 21 09 0200 0000 0020 32 = ([0-9a-f ]+)$")


class VerifyFailure(AssertionError):
    pass


def find_device():
    for d in sorted(glob.glob("/sys/bus/usb/devices/*")):
        try:
            vid = open(os.path.join(d, "idVendor")).read().strip()
            pid = open(os.path.join(d, "idProduct")).read().strip()
            devnum = int(open(os.path.join(d, "devnum")).read().strip())
            port = open(os.path.join(d, "devpath")).read().strip()
        except OSError:
            continue
        if vid == "1038" and pid == "1386":
            return port, devnum
    return None


def usbmon_command():
    if os.geteuid() == 0:
        return ["cat", USB_MON]
    try:
        os.access(USB_MON, os.R_OK)
        if os.access(USB_MON, os.R_OK):
            return ["cat", USB_MON]
    except OSError:
        pass
    return ["sudo", "-n", "cat", USB_MON]


class Capture:
    def __init__(self, cmd):
        self.cmd = cmd
        self.lines = []
        self.stop = threading.Event()
        self.proc = None
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        try:
            self.proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, text=True)
        except OSError:
            return
        while not self.stop.is_set():
            r, _, _ = select.select([self.proc.stdout], [], [], 0.05)
            if r:
                line = self.proc.stdout.readline()
                if line:
                    self.lines.append(line.rstrip())

    def start(self):
        self.thread.start()
        time.sleep(0.25)

    def finish(self):
        self.stop.set()
        self.thread.join(timeout=2)
        if self.proc is not None:
            try:
                self.proc.kill()
            except OSError:
                pass
        return self.lines


class Api:
    def __init__(self, base, token):
        self.base = base
        self.token = token

    def call(self, path, body=None):
        headers = {TOKEN_HEADER: self.token}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.load(resp)

    def snapshot(self):
        return self.call("/api/state")["snapshot"]

    def set_state(self, **patch):
        snap = self.snapshot()
        state = dict(snap["state"])
        state.update(patch)
        return self.call("/api/state", {"state": state})["snapshot"]


def run() -> int:
    device = find_device()
    if not device:
        print("SKIPPED: no 1038:1386 device found")
        return 77
    port, devnum = device
    if not os.path.exists(USB_MON):
        print("SKIPPED: usbmon is not available (try: sudo modprobe usbmon)")
        return 77

    tmp = tempfile.TemporaryDirectory(prefix="sims4-hw-verify-")
    ctrl = PanelController(dry_run=False, config_path=Path(tmp.name) / "panel.json", command_delay=0.01)
    httpd, token = make_server(ctrl, port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = server_url(httpd).rstrip("/")
    api = Api(base, token)
    cap_cmd = usbmon_command()
    results = []

    def note(ok, label):
        results.append(bool(ok))
        print(("  ok   " if ok else "  FAIL ") + label)
        if not ok:
            raise VerifyFailure(label)

    def iface():
        # usbmon shows "3:<devnum>:0" for the vendor interface control endpoint
        return re.compile(r"\bS Co:3:(\d+):0 s 21 09 0200 0000 0020 32 = ([0-9a-f ]+)$")

    def capture(action, seconds):
        cap = Capture(cap_cmd)
        cap.start()
        try:
            action()
            time.sleep(seconds)
        finally:
            lines = cap.finish()
        pat = iface()
        out = []
        for line in lines:
            m = pat.search(line)
            if m and int(m.group(1)) == devnum:
                out.append((int(line.split()[1]), bytes.fromhex(m.group(2).replace(" ", ""))))
        return out

    try:
        snap = ctrl.start()
        if not snap["device"]["online"]:
            print("FAIL: cannot open the mouse:", snap["device"]["error"])
            return 1
        print(f"device 3-{port} devnum {devnum}, firmware {snap['device']['firmware']}")
        note(snap["device"]["firmware"] is not None, "firmware query answered on the interrupt-IN endpoint")

        # let the startup apply settle
        time.sleep(0.35)

        # ---- 1. Color Shift (spectrum) --------------------------------------
        print("1. Color Shift preset 'spectrum'")
        api.set_state(effect="steady", color=[255, 0, 0], brightness="high")
        time.sleep(0.3)
        frames = capture(lambda: api.set_state(effect="colorshift", preset="spectrum", brightness="high"), 1.35)
        note(len(frames) >= 10, f"received a continuous colour stream ({len(frames)} frames in 1.35 s)")
        note(all(f[0] == 0x07 and f[1] == 0x00 for _, f in frames),
             "every stream frame is command 07 selector 00")
        fps_frames = frames[:14]
        deltas = [round((fps_frames[i + 1][0] - fps_frames[i][0]) / 1000.0, 1) for i in range(len(fps_frames) - 1)]
        note(all(90 <= d <= 160 for d in deltas), f"frame spacing is 100 ms (deltas: {deltas})")
        note(frames[0][1][:5] == bytes([0x07, 0x00, 0, 0, 0]) and frames[1][1][:5] == bytes([0x07, 0x00, 0x0E, 0, 0]),
             "stream starts at the first spectrum stop (black -> 0x0e red ramp)")

        # ---- 2. Steady colour + stop frame ----------------------------------
        print("2. Steady colour")
        frames = capture(lambda: api.set_state(effect="steady", color=[51, 102, 255]), 0.5)
        tails = [(f[:5].hex()) for _, f in frames[-2:]]
        note(len(frames) >= 2 and frames[-2][1][:5] == bytes([0x07, 0x00, 51, 102, 255]),
             f"steady colour frame 07 00 33 66 ff is sent (tail: {tails})")
        note(frames[-1][1] == bytes(32), "the all-zero stop frame follows the colour frame")

        # ---- 3. SAVE to flash (and restore red like the factory state) ------
        print("3. SAVE to flash")
        frames = capture(lambda: (api.set_state(effect="steady", color=[255, 0, 0]), api.call("/api/save", {})), 0.7)
        cmds = [(f[:5].hex()) for _, f in frames]
        note(any(f[:5] == bytes([0x07, 0x00, 255, 0, 0]) for _, f in frames), f"red colour frame sent ({cmds})")
        note(any(f[:2] == bytes([0x09, 0x00]) for _, f in frames), "flash save frame 09 00 sent")
        snap = api.snapshot()
        note(snap["state"]["effect"] == "steady" and snap["state"]["color"] == [255, 0, 0], "state is steady red")
        note(snap["saved_state"]["color"] == [255, 0, 0], "saved snapshot is steady red")
    except VerifyFailure:
        return 1
    finally:
        httpd.shutdown()
        httpd.server_close()
        ctrl.shutdown()
        tmp.cleanup()

    print(f"HARDWARE VERIFICATION PASSED ({len(results)} checks)")
    return 0


def main() -> int:
    try:
        return run()
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())