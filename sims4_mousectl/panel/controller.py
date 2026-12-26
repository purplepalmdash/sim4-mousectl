"""Backend controller of the panel: HID I/O, lighting effects and profiles.

The controller is UI-agnostic; the HTTP server (``server.py``) and the unit
tests drive it directly.
"""

from __future__ import annotations

import copy
import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .. import device, effects, protocol
from ..colors import scale_rgb
from . import state as st

DEFAULT_PROFILE = "The Sims 4 Config"
CONFIG_VERSION = 1


def default_config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return Path(base) / "sims4-mousectl" / "panel.json"


class ConfigStore:
    """Loads / saves the profiles file (JSON)."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self) -> Optional[dict]:
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return None

    def save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)


class PanelController:
    """State machine + HID bridge behind the graphical panel."""

    def __init__(
        self,
        dry_run: bool = False,
        config_path: Optional[Path] = None,
        sysfs_root: str = "/sys/class/hidraw",
        command_delay: Optional[float] = None,
    ):
        self.dry_run = bool(dry_run)
        self.sysfs_root = sysfs_root
        self.command_delay = protocol.COMMAND_DELAY if command_delay is None else float(command_delay)
        self.store = ConfigStore(config_path or default_config_path())

        self._state_lock = threading.RLock()
        self._io_lock = threading.RLock()

        self.transport: Any = None
        self.device_path: Optional[str] = None
        self.online = False
        self.firmware: Optional[str] = None
        self.last_error: Optional[str] = None

        self._effect_thread: Optional[threading.Thread] = None
        self._effect_stop: Optional[threading.Event] = None
        self._applied_state: Optional[Dict[str, Any]] = None
        self.live_preview = True

        # Profiles (name -> state), the last flash-saved snapshot and the active state.
        self.profiles: Dict[str, Dict[str, Any]] = {DEFAULT_PROFILE: copy.deepcopy(st.DEFAULT_STATE)}
        self.profile_name = DEFAULT_PROFILE
        self.saved_state: Dict[str, Any] = copy.deepcopy(st.DEFAULT_STATE)
        self.state: Dict[str, Any] = copy.deepcopy(st.DEFAULT_STATE)

        self._load_config()
        if self.dry_run:
            self.transport = device.DryRunTransport().open()
            self.device_path = "(dry-run)"
            self.online = True

    # ------------------------------------------------------------------ config file

    def _load_config(self) -> None:
        raw = self.store.load()
        if not isinstance(raw, dict):
            return
        profiles: Dict[str, Dict[str, Any]] = {}
        raw_profiles = raw.get("profiles")
        if isinstance(raw_profiles, dict):
            for name, value in raw_profiles.items():
                if not isinstance(name, str) or not name.strip() or len(name) > 40:
                    continue
                try:
                    profiles[name] = st.normalize_state(value)
                except st.StateError:
                    continue
        if not profiles:
            return
        self.profiles = profiles
        current = raw.get("current")
        if current not in profiles:
            current = next(iter(profiles))
        self.profile_name = current
        self.state = copy.deepcopy(profiles[current])
        try:
            self.saved_state = st.normalize_state(raw.get("saved"))
        except st.StateError:
            self.saved_state = copy.deepcopy(self.state)

    def _persist_locked(self) -> None:
        data = {
            "version": CONFIG_VERSION,
            "profiles": self.profiles,
            "current": self.profile_name,
            "saved": self.saved_state,
        }
        try:
            self.store.save(data)
        except OSError as exc:
            self.last_error = f"cannot write config: {exc}"

    # ------------------------------------------------------------------ HID I/O

    @property
    def dry_frames(self) -> List[bytes]:
        transport = self.transport
        if isinstance(transport, device.DryRunTransport):
            return transport.frames
        return []

    def _open_transport_locked(self) -> bool:
        """Open the hidraw node.  Caller holds _io_lock."""
        if self.dry_run:
            if self.transport is None:
                self.transport = device.DryRunTransport().open()
                self.device_path = "(dry-run)"
            self.online = True
            return True
        if self.transport is not None:
            return True
        try:
            path = device.find_device(self.sysfs_root)
            self.transport = device.HidrawTransport(path).open()
        except device.MouseError as exc:
            self.online = False
            self.last_error = str(exc)
            return False
        self.device_path = path
        self.online = True
        self.last_error = None
        return True

    def _close_transport_locked(self) -> None:
        if self.transport is not None:
            try:
                self.transport.close()
            except Exception:  # pragma: no cover - defensive
                pass
        self.transport = None
        if not self.dry_run:
            self.online = False

    def _write_raw(self, frame: bytes) -> bool:
        """Write one 33-byte frame; on failure drop the transport and mark offline."""
        with self._io_lock:
            if self.transport is None and not self._open_transport_locked():
                return False
            try:
                self.transport.write(frame)
            except device.MouseError as exc:
                self.last_error = str(exc)
                self._close_transport_locked()
                self.online = False
                return False
            if not self.dry_run and self.command_delay > 0:
                time.sleep(self.command_delay)
            return True

    def _read_firmware_locked(self) -> None:
        if self.dry_run or self.transport is None:
            self.firmware = None
            return
        with self._io_lock:
            if self.transport is None:
                return
            try:
                self.transport.write(protocol.firmware_query_frame())
                time.sleep(self.command_delay)
                response = self.transport.read(0.5)
            except (device.MouseError, OSError):
                response = None
        self.firmware = protocol.parse_firmware(response)

    # ------------------------------------------------------------------ lighting

    def _stop_effect_locked(self) -> None:
        thread, stop = self._effect_thread, self._effect_stop
        self._effect_thread = None
        self._effect_stop = None
        if stop is not None:
            stop.set()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1.5)

    def _start_effect_locked(self, state: Dict[str, Any]) -> None:
        stops = st.preset_stops(state)
        period = st.preset_period(state)
        effect_fn = effects.make_shift(stops, period=period)
        factor = st.brightness_factor(state)
        interval = protocol.SEQUENCE_STEP_INTERVAL
        stop = threading.Event()

        def run() -> None:
            started = time.monotonic()
            index = 0
            while not stop.is_set():
                rgb = scale_rgb(effect_fn(index * interval), factor)
                if not self._write_raw(protocol.led_color_frame(rgb)):
                    break
                index += 1
                wait = started + index * interval - time.monotonic()
                if wait > 0 and stop.wait(wait):
                    break

        thread = threading.Thread(target=run, name="sims4-panel-effect", daemon=True)
        self._effect_thread = thread
        self._effect_stop = stop
        thread.start()

    def _apply_lighting_locked(self, state: Dict[str, Any]) -> None:
        self._stop_effect_locked()
        effect = state["effect"]
        if effect == "off":
            self._write_raw(protocol.led_color_frame((0, 0, 0)))
            self._write_raw(protocol.stop_sequence_frame())
        elif effect == "steady":
            self._write_raw(protocol.led_color_frame(st.scaled(state["color"], state)))
            self._write_raw(protocol.stop_sequence_frame())
        else:  # colorshift
            self._start_effect_locked(state)

    def _apply_full_locked(self, state: Dict[str, Any]) -> None:
        self._apply_lighting_locked(state)
        self._write_raw(protocol.resolution_frame(state["cpi"]))
        self._write_raw(protocol.polling_rate_frame(state["polling"]))
        self._applied_state = copy.deepcopy(state) if self.online else None

    def _apply_diff_locked(self, new: Dict[str, Any]) -> None:
        applied = self._applied_state
        if applied is None:
            self._apply_full_locked(new)
            return
        if st.lighting_signature(applied) != st.lighting_signature(new):
            self._apply_lighting_locked(new)
        if applied["cpi"] != new["cpi"]:
            self._write_raw(protocol.resolution_frame(new["cpi"]))
        if applied["polling"] != new["polling"]:
            self._write_raw(protocol.polling_rate_frame(new["polling"]))
        self._applied_state = copy.deepcopy(new) if self.online else None

    # ------------------------------------------------------------------ lifecycle

    def start(self) -> Dict[str, Any]:
        """Connect, read the firmware version and deploy the active profile."""
        with self._state_lock:
            with self._io_lock:
                opened = self._open_transport_locked()
            if opened:
                self._read_firmware_locked()
            if self.online and self.live_preview:
                self._apply_full_locked(self.state)
            return self._snapshot_locked()

    def reconnect(self) -> Dict[str, Any]:
        with self._state_lock:
            with self._io_lock:
                self._close_transport_locked()
                self._applied_state = None
                opened = self._open_transport_locked()
            if opened:
                self._read_firmware_locked()
                if self.live_preview:
                    self._apply_full_locked(self.state)
            return self._snapshot_locked()

    def shutdown(self) -> None:
        with self._state_lock:
            self._stop_effect_locked()
            with self._io_lock:
                self._close_transport_locked()

    # ------------------------------------------------------------------ public actions

    def snapshot(self) -> Dict[str, Any]:
        with self._state_lock:
            return self._snapshot_locked()

    def _snapshot_locked(self) -> Dict[str, Any]:
        return {
            "state": copy.deepcopy(self.state),
            "saved_state": copy.deepcopy(self.saved_state),
            "profiles": list(self.profiles.keys()),
            "current_profile": self.profile_name,
            "live_preview": bool(self.live_preview),
            "applied": self._applied_state is not None,
            "device": {
                "online": bool(self.online),
                "path": self.device_path,
                "dry_run": self.dry_run,
                "firmware": self.firmware,
                "error": self.last_error,
            },
            "presets": st.preset_summaries(),
            "choices": {
                "brightness": list(st.BRIGHTNESS_CHOICES),
                "cpi": list(st.CPI_CHOICES),
                "polling": list(st.POLLING_CHOICES),
                "effects": list(st.EFFECTS),
                "presets": list(st.PRESETS),
            },
            "brightness_factors": dict(st.BRIGHTNESS_FACTORS),
            "custom_color_limits": [st.CUSTOM_COLOR_MIN, st.CUSTOM_COLOR_MAX],
        }

    def apply_state(self, raw_state: Any) -> Dict[str, Any]:
        new_state = st.normalize_state(raw_state)  # may raise StateError
        with self._state_lock:
            self.state = new_state
            self.profiles[self.profile_name] = copy.deepcopy(new_state)
            self._persist_locked()
            if self.live_preview:
                self._apply_diff_locked(new_state)
            return self._snapshot_locked()

    def set_live_preview(self, on: bool) -> Dict[str, Any]:
        with self._state_lock:
            on = bool(on)
            if on == self.live_preview:
                return self._snapshot_locked()
            self.live_preview = on
            if on:
                self._apply_full_locked(self.state)
            else:
                self._stop_effect_locked()
                self._applied_state = None
            return self._snapshot_locked()

    def save(self) -> Dict[str, Any]:
        with self._state_lock:
            self._apply_full_locked(self.state)
            self._write_raw(protocol.save_frame())
            if self.online:
                self.saved_state = copy.deepcopy(self.state)
            self._persist_locked()
            return self._snapshot_locked()

    def revert(self) -> Dict[str, Any]:
        with self._state_lock:
            self.state = copy.deepcopy(self.saved_state)
            self.profiles[self.profile_name] = copy.deepcopy(self.state)
            self._apply_full_locked(self.state)
            self._persist_locked()
            return self._snapshot_locked()

    @staticmethod
    def _clean_profile_name(name: Any) -> str:
        if not isinstance(name, str):
            raise st.StateError("profile name must be a string")
        cleaned = " ".join(name.split())
        if not cleaned:
            raise st.StateError("profile name cannot be empty")
        if len(cleaned) > 40:
            raise st.StateError("profile name is too long (max 40 characters)")
        return cleaned

    def _unique_profile_name(self, base: str = "Custom") -> str:
        if base not in self.profiles:
            return base
        index = 2
        while f"{base} {index}" in self.profiles:
            index += 1
        return f"{base} {index}"

    def select_profile(self, name: Any) -> Dict[str, Any]:
        if not isinstance(name, str) or name not in self.profiles:
            raise st.StateError(f"unknown profile {name!r}")
        with self._state_lock:
            self.profile_name = name
            self.state = copy.deepcopy(self.profiles[name])
            self._apply_full_locked(self.state)
            self._persist_locked()
            return self._snapshot_locked()

    def new_profile(self, name: Any = None) -> Dict[str, Any]:
        with self._state_lock:
            if name is None:
                cleaned = self._unique_profile_name()
            else:
                cleaned = self._clean_profile_name(name)
                if cleaned in self.profiles:
                    raise st.StateError(f"profile {cleaned!r} already exists")
            self.profiles[cleaned] = copy.deepcopy(self.state)
            self.profile_name = cleaned
            self._persist_locked()
            return self._snapshot_locked()

    def delete_profile(self, name: Any) -> Dict[str, Any]:
        if not isinstance(name, str) or name not in self.profiles:
            raise st.StateError(f"unknown profile {name!r}")
        if name == self.profile_name:
            raise st.StateError("cannot delete the active profile")
        if len(self.profiles) <= 1:
            raise st.StateError("at least one profile must remain")
        with self._state_lock:
            del self.profiles[name]
            self._persist_locked()
            return self._snapshot_locked()