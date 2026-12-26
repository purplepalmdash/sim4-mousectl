"""Finding and talking to the mouse's vendor HID interface on Linux.

Only the kernel's hidraw character device is used, so the tool has no
dependency beyond the Python standard library.  Run ``install.sh`` once to
install the udev rule, or run commands with sudo.
"""

from __future__ import annotations

import os
import select
from dataclasses import dataclass
from typing import List, Optional, Tuple

from . import protocol


class MouseError(Exception):
    """Base class for device errors."""


class MouseNotFoundError(MouseError):
    pass


class MousePermissionError(MouseError):
    pass


@dataclass
class Candidate:
    path: str           # e.g. /dev/hidraw0
    sysfs_name: str     # e.g. hidraw0
    vendor_interface: bool


def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def _parse_hid_id(uevent: str) -> Optional[Tuple[int, int, int]]:
    """Return (bus, vendor, product) from the HID_ID=... line, if present."""
    for line in uevent.splitlines():
        if not line.startswith("HID_ID="):
            continue
        parts = line.split("=", 1)[1].strip().split(":")
        if len(parts) != 3:
            continue
        try:
            return int(parts[0], 16), int(parts[1], 16), int(parts[2], 16)
        except ValueError:
            continue
    return None


def _is_vendor_interface(sysfs_name: str, sysfs_root: str) -> bool:
    """True if the report descriptor starts with Usage Page 0xFFC0 (vendor)."""
    desc_path = os.path.join(sysfs_root, sysfs_name, "device", "report_descriptor")
    try:
        with open(desc_path, "rb") as fh:
            head = fh.read(2)
    except OSError:
        return False
    # 06 c0 ff = Usage Page (Vendor-Defined 0xFFC0)
    return head[:2] == b"\x06\xc0"


def list_candidates(sysfs_root: str = "/sys/class/hidraw") -> List[Candidate]:
    """List hidraw nodes belonging to the Sims 4 mouse (1038:1386)."""
    result: List[Candidate] = []
    for sysfs_name in sorted(os.listdir(sysfs_root)) if os.path.isdir(sysfs_root) else []:
        if not sysfs_name.startswith("hidraw"):
            continue
        uevent = _read_text(os.path.join(sysfs_root, sysfs_name, "device", "uevent"))
        hid = _parse_hid_id(uevent)
        # HID_ID is "bus:vendor:product"; bus 3 is USB.
        if hid is None or hid[1:] != (protocol.VENDOR_ID, protocol.PRODUCT_ID):
            continue
        result.append(
            Candidate(
                path="/dev/" + sysfs_name,
                sysfs_name=sysfs_name,
                vendor_interface=_is_vendor_interface(sysfs_name, sysfs_root),
            )
        )
    return result


def find_device(sysfs_root: str = "/sys/class/hidraw") -> str:
    """Return the hidraw node of the mouse's vendor/config interface.

    Falls back to the first hidraw node of the device if the report
    descriptor cannot be read (for example when sysfs permissions differ).
    """
    candidates = list_candidates(sysfs_root)
    if not candidates:
        raise MouseNotFoundError(
            f"no hidraw node found for {protocol.VENDOR_ID:04x}:{protocol.PRODUCT_ID:04x} "
            f"({protocol.PRODUCT_NAME}); is the mouse plugged in?"
        )
    for cand in candidates:
        if cand.vendor_interface:
            return cand.path
    return candidates[0].path


class HidrawTransport:
    """Sends 33-byte frames to /dev/hidrawN and reads optional replies."""

    def __init__(self, path: str):
        self.path = path
        self.fd: Optional[int] = None

    def open(self) -> "HidrawTransport":
        try:
            self.fd = os.open(self.path, os.O_RDWR)
        except PermissionError as exc:
            raise MousePermissionError(
                f"permission denied opening {self.path}; install the udev rule "
                f"(sudo ./install.sh) or run with sudo"
            ) from exc
        except OSError as exc:
            raise MouseError(f"cannot open {self.path}: {exc}") from exc
        return self

    def write(self, frame: bytes) -> None:
        if self.fd is None:
            raise MouseError("transport is not open")
        if len(frame) != protocol.FRAME_SIZE:
            raise ValueError(f"frame must be {protocol.FRAME_SIZE} bytes, got {len(frame)}")
        try:
            written = os.write(self.fd, frame)
        except OSError as exc:
            raise MouseError(f"writing to {self.path} failed: {exc}") from exc
        if written != len(frame):
            raise MouseError(f"short write to {self.path}: {written}/{len(frame)}")

    def read(self, timeout: float = 0.5) -> Optional[bytes]:
        if self.fd is None:
            raise MouseError("transport is not open")
        readable, _, _ = select.select([self.fd], [], [], timeout)
        if not readable:
            return None
        try:
            return os.read(self.fd, 64)
        except OSError:
            return None

    def close(self) -> None:
        if self.fd is not None:
            try:
                os.close(self.fd)
            finally:
                self.fd = None

    def __enter__(self) -> "HidrawTransport":
        return self.open()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


class DryRunTransport:
    """Records frames instead of sending them; used by --dry-run and tests."""

    def __init__(self) -> None:
        self.frames: List[bytes] = []

    def open(self) -> "DryRunTransport":
        return self

    def write(self, frame: bytes) -> None:
        if len(frame) != protocol.FRAME_SIZE:
            raise ValueError(f"frame must be {protocol.FRAME_SIZE} bytes, got {len(frame)}")
        self.frames.append(bytes(frame))

    def read(self, timeout: float = 0.5) -> Optional[bytes]:
        return None

    def close(self) -> None:
        pass

    def __enter__(self) -> "DryRunTransport":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        pass