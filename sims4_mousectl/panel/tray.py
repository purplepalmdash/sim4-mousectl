"""Resident system-tray front-end for the panel (GTK3 + Ayatana AppIndicator).

This module keeps the pure helper functions (autostart entry, runtime URL file,
quick-lighting presets) importable without PyGObject; ``run_tray()`` imports
``gi`` lazily and raises :class:`TrayUnavailable` when the desktop bindings are
missing.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import sys
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from .. import __version__
from .controller import PanelController

APP_ID = "sims4-mouse-panel"
ICON_NAME = "sims4-mouse-panel"
AUTOSTART_FILENAME = "sims4-mouse-tray.desktop"
RUNTIME_FILENAME = "sims4-mousectl-tray.json"

#: UI languages shipped with the panel (static/locale-<code>.json).
LOCALES = ("en", "zh-CN", "zh-TW", "ja")
DEFAULT_LOCALE = "en"

#: Quick lighting actions offered in the tray menu: (message key, vars, state patch).
QUICK_ACTIONS: List[Tuple[str, Dict[str, Any], Dict[str, Any]]] = [
    ("tray.quick_red", {}, {"effect": "steady", "color": [255, 0, 0]}),
    ("tray.quick_sims", {}, {"effect": "steady", "color": [25, 255, 0]}),
    ("tray.quick_blue", {}, {"effect": "steady", "color": [0, 0, 255]}),
    ("tray.quick_preset", {"preset": "aurora"}, {"effect": "colorshift", "preset": "aurora"}),
    ("tray.quick_preset", {"preset": "ember"}, {"effect": "colorshift", "preset": "ember"}),
    ("tray.quick_preset", {"preset": "ocean"}, {"effect": "colorshift", "preset": "ocean"}),
    ("tray.quick_preset", {"preset": "spectrum"}, {"effect": "colorshift", "preset": "spectrum"}),
    ("tray.quick_off", {}, {"effect": "off"}),
]


# --------------------------------------------------------------------------- i18n helpers


def normalize_locale(raw: Optional[str]) -> Optional[str]:
    """Map a locale-ish string (zh_CN.UTF-8, zh-Hant, ja_JP) to one of LOCALES."""
    if not raw:
        return None
    value = str(raw).strip().lower().replace("_", "-")
    if not value:
        return None
    if value.startswith("zh"):
        if any(token in value for token in ("tw", "hk", "mo", "hant")):
            return "zh-TW"
        return "zh-CN"
    if value.startswith("ja"):
        return "ja"
    if value.startswith("en"):
        return "en"
    for code in LOCALES:
        base = code.lower()
        if value == base or value.split("-")[0] == base.split("-")[0]:
            return code
    return None


def detect_locale() -> str:
    """Detect the desktop UI language from the POSIX locale environment."""
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        raw = os.environ.get(name)
        if not raw:
            continue
        # LANGUAGE may contain a priority list ("zh_CN:en_US")
        for part in raw.split(":"):
            base = part.split(".")[0].split("@")[0]
            code = normalize_locale(base)
            if code:
                return code
    return DEFAULT_LOCALE


def _locale_file(code: str) -> Path:
    return Path(__file__).resolve().parent / "static" / f"locale-{code}.json"


def load_locale(code: str) -> Dict[str, Any]:
    try:
        with open(_locale_file(code), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _lookup(data: Dict[str, Any], key: str):
    current: Any = data
    for part in str(key).split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def make_translator(lang: Optional[str] = None):
    """Return ``t(key, vars)`` for the tray UI with English fallback."""
    code = normalize_locale(lang) or detect_locale()
    if code not in LOCALES:
        code = DEFAULT_LOCALE
    english = load_locale(DEFAULT_LOCALE)
    data = english if code == DEFAULT_LOCALE else load_locale(code)
    if not data:
        data = english

    def translate(key: str, variables: Optional[Dict[str, Any]] = None) -> str:
        value = _lookup(data, key)
        if not isinstance(value, str):
            value = _lookup(english, key)
        if not isinstance(value, str):
            return str(key)
        if variables:
            for name, replacement in variables.items():
                value = value.replace("{" + name + "}", str(replacement))
        return value

    translate.locale = code  # type: ignore[attr-defined]
    return translate


def quick_action_label(tr, key: str, variables: Dict[str, Any]) -> str:
    """Build a localized tray quick-action label (preset names are translated too)."""
    if "preset" in variables:
        preset = variables["preset"]
        preset_name = tr(f"presets.{preset}.label")
        if preset_name == f"presets.{preset}.label":
            preset_name = preset.capitalize()
        return tr(key, {"name": preset_name})
    return tr(key)


class TrayUnavailable(RuntimeError):
    """PyGObject / AppIndicator (or a GTK display) is not available."""


# --------------------------------------------------------------------------- pure helpers


def config_home() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return Path(base)


def autostart_path() -> Path:
    return config_home() / "autostart" / AUTOSTART_FILENAME


def runtime_dir() -> Path:
    base = os.environ.get("XDG_RUNTIME_DIR")
    if base:
        return Path(base) / "sims4-mousectl"
    return config_home().parent / "cache" / "sims4-mousectl"


def runtime_path() -> Path:
    return runtime_dir() / RUNTIME_FILENAME


def autostart_command() -> str:
    """Command used in the autostart entry (must work at the next login)."""
    found = shutil.which("sims4-mouse-tray")
    if found:
        return found
    repo_launcher = Path(__file__).resolve().parents[2] / "bin" / "sims4-mouse-tray"
    if repo_launcher.is_file():
        return str(repo_launcher)
    return "sims4-mouse-tray"


def autostart_desktop_entry() -> str:
    command = autostart_command()
    if any(ch.isspace() for ch in command):
        command = '"' + command + '"'
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Sims 4 Mouse Tray\n"
        "Name[zh_CN]=模拟人生4 鼠标托盘\n"
        "Name[zh_TW]=模擬市民4 滑鼠托盤\n"
        "Name[ja]=Sims 4 マウス トレイ\n"
        "Comment=Resident tray icon for the Sims 4 Mouse Panel\n"
        "Comment[zh_CN]=《模拟人生4》鼠标控制面板的常驻托盘图标\n"
        "Comment[zh_TW]=《模擬市民4》滑鼠控制面板的常駐托盤圖示\n"
        "Comment[ja]=The Sims 4 マウスパネルの常駐トレイアイコン\n"
        f"Exec={command}\n"
        f"Icon={ICON_NAME}\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
        "StartupNotify=false\n"
    )


def autostart_enabled() -> bool:
    return autostart_path().is_file()


def enable_autostart() -> Path:
    """Create/refresh ~/.config/autostart/sims4-mouse-tray.desktop."""
    path = autostart_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(autostart_desktop_entry(), encoding="utf-8")
    os.replace(tmp, path)
    return path


def disable_autostart() -> None:
    try:
        autostart_path().unlink()
    except FileNotFoundError:
        pass


def _url_reachable(url: str, timeout: float = 0.25) -> bool:
    try:
        parsed = urlparse(url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def write_runtime(url: str, pid: Optional[int] = None) -> Path:
    path = runtime_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps({"pid": int(pid if pid is not None else os.getpid()), "url": url, "version": __version__}),
        encoding="utf-8",
    )
    os.replace(tmp, path)
    return path


def read_runtime() -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(runtime_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def clear_runtime(pid: Optional[int] = None) -> None:
    """Remove the runtime file if it belongs to this process (or pid is omitted)."""
    path = runtime_path()
    data = read_runtime()
    if data is None:
        return
    if pid is not None and data.get("pid") != pid:
        return
    if pid is None and data.get("pid") != os.getpid():
        return
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def live_tray_url() -> Optional[str]:
    """Return the URL of a running tray instance, if its process is alive and listening."""
    data = read_runtime()
    if not data:
        return None
    pid, url = data.get("pid"), data.get("url")
    if not isinstance(pid, int) or not isinstance(url, str):
        return None
    try:
        os.kill(pid, 0)
    except OSError:
        return None
    return url if _url_reachable(url) else None


# --------------------------------------------------------------------------- GTK tray


def find_icon_dir() -> Optional[Path]:
    """Directory that actually contains sims4-mouse-panel.svg for the indicator theme path."""
    candidates = [
        Path(__file__).resolve().parents[2] / "packaging",
        Path("/usr/share/icons/hicolor/scalable/apps"),
        Path(os.path.expanduser("~/.local/share/icons/hicolor/scalable/apps")),
    ]
    for candidate in candidates:
        if (candidate / f"{ICON_NAME}.svg").is_file():
            return candidate
    return None


def _import_gtk():
    try:
        import gi
    except ImportError as exc:  # pragma: no cover - depends on desktop packages
        raise TrayUnavailable("PyGObject (python3-gi) is not installed") from exc
    try:
        gi.require_version("Gtk", "3.0")
        from gi.repository import GLib, Gtk
    except (ValueError, ImportError) as exc:  # pragma: no cover
        raise TrayUnavailable(f"GTK 3 typelibs are not available: {exc}") from exc
    indicator = None
    try:
        gi.require_version("AyatanaAppIndicator3", "0.1")
        from gi.repository import AyatanaAppIndicator3 as indicator  # type: ignore
    except (ValueError, ImportError):
        try:
            gi.require_version("AppIndicator3", "0.1")
            from gi.repository import AppIndicator3 as indicator  # type: ignore
        except (ValueError, ImportError) as exc:  # pragma: no cover
            raise TrayUnavailable(
                "no AppIndicator typelib (install gir1.2-ayatanaappindicator3-0.1)"
            ) from exc
    return Gtk, GLib, indicator


def _notify(title: str, body: str) -> None:
    if shutil.which("notify-send"):
        try:
            import subprocess

            subprocess.run(["notify-send", "-a", "Sims 4 Mouse Panel", title, body],
                           check=False, timeout=3)
        except Exception:
            pass


def _add_lang(url: str, lang: Optional[str]) -> str:
    if not lang:
        return url
    code = normalize_locale(lang) or DEFAULT_LOCALE
    return f"{url}{'&' if '?' in url else '?'}lang={code}"


def run_tray(controller: PanelController, httpd, url: str, open_browser: bool = False,
             lang: Optional[str] = None, advertise: bool = True) -> int:
    """Show the resident tray icon and run the GTK main loop until Quit.

    ``advertise`` controls whether this instance publishes its URL in the runtime
    file (only the default single-instance tray should own that file).
    """
    Gtk, GLib, AppIndicator = _import_gtk()
    tr = make_translator(lang)

    indicator = AppIndicator.Indicator.new(
        APP_ID, ICON_NAME, AppIndicator.IndicatorCategory.APPLICATION_STATUS
    )
    icon_dir = find_icon_dir()
    if icon_dir is not None:
        try:
            indicator.set_icon_theme_path(str(icon_dir))
        except Exception:
            pass
    indicator.set_icon_full(ICON_NAME, tr("tray.title"))
    indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
    try:
        indicator.set_title(tr("tray.title"))
    except Exception:
        pass

    state: Dict[str, Any] = {"quitting": False, "status_item": None, "title": tr("tray.title")}
    panel_url = _add_lang(url, lang)

    def status_text() -> str:
        try:
            dev = controller.snapshot()["device"]
        except Exception:
            return "?"
        if dev.get("online"):
            text = tr("tray.connected")
            if dev.get("firmware"):
                text += " · " + tr("tray.fw", {"fw": dev["firmware"]})
            if dev.get("dry_run"):
                text += " " + tr("tray.dry_run")
            return text
        return tr("tray.offline")

    def open_panel(*_args) -> None:
        try:
            webbrowser.open(panel_url)
        except Exception:
            pass

    def quit_tray(*_args) -> None:
        if state["quitting"]:
            return
        state["quitting"] = True
        try:
            indicator.set_status(AppIndicator.IndicatorStatus.PASSIVE)
        except Exception:
            pass
        try:
            httpd.shutdown()
        except Exception:
            pass
        try:
            controller.shutdown()
        except Exception:
            pass
        if advertise:
            clear_runtime(pid=os.getpid())
        try:
            Gtk.main_quit()
        except Exception:
            pass

    def apply_quick(_item, patch: Dict[str, Any]) -> None:
        try:
            if not controller.live_preview:
                controller.set_live_preview(True)
            current = controller.snapshot()["state"]
            merged = dict(current)
            merged.update(patch)
            controller.apply_state(merged)
        except Exception as exc:  # pragma: no cover - runtime guard
            print(f"sims4-mouse-tray: quick action failed: {exc}", file=sys.stderr, flush=True)
            _notify("Sims 4 Mouse Panel", f"Quick action failed: {exc}")

    def toggle_autostart(item) -> None:
        try:
            if item.get_active():
                enable_autostart()
            else:
                disable_autostart()
        except OSError as exc:  # pragma: no cover
            print(f"sims4-mouse-tray: autostart update failed: {exc}", file=sys.stderr, flush=True)
            _notify("Sims 4 Mouse Panel", f"Cannot update autostart: {exc}")
            item.set_active(not item.get_active())

    menu = Gtk.Menu()

    open_item = Gtk.MenuItem(label=tr("tray.open"))
    open_item.connect("activate", open_panel)
    menu.append(open_item)

    status_item = Gtk.MenuItem(label="…")
    status_item.set_sensitive(False)
    menu.append(status_item)
    state["status_item"] = status_item

    menu.append(Gtk.SeparatorMenuItem())

    quick_item = Gtk.MenuItem(label=tr("tray.quick"))
    quick_menu = Gtk.Menu()
    for key, variables, patch in QUICK_ACTIONS:
        item = Gtk.MenuItem(label=quick_action_label(tr, key, variables))
        item.connect("activate", apply_quick, dict(patch))
        quick_menu.append(item)
    quick_item.set_submenu(quick_menu)
    menu.append(quick_item)

    menu.append(Gtk.SeparatorMenuItem())

    autostart_item = Gtk.CheckMenuItem(label=tr("tray.autostart"))
    autostart_item.set_active(autostart_enabled())
    autostart_item.connect("toggled", toggle_autostart)
    menu.append(autostart_item)

    menu.append(Gtk.SeparatorMenuItem())

    quit_item = Gtk.MenuItem(label=tr("tray.quit"))
    quit_item.connect("activate", quit_tray)
    menu.append(quit_item)

    menu.show_all()
    indicator.set_menu(menu)

    # Secondary (middle) click opens the panel on hosts that support it.
    try:
        indicator.set_secondary_activate_target(open_item)
    except Exception:
        pass

    def refresh_status() -> bool:
        text = status_text()
        status_item.set_label(text)
        state["title"] = f"{tr('tray.title')} — {text}"
        try:
            indicator.set_title(state["title"])
        except Exception:
            pass
        return True

    refresh_status()
    GLib.timeout_add_seconds(3, refresh_status)

    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        try:
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signum, lambda *_: (quit_tray(), False)[1])
        except Exception:
            pass

    if advertise:
        write_runtime(url, os.getpid())
    print(f"  tray:   {state['title']} · {url}", flush=True)
    if open_browser:
        open_panel()

    try:
        Gtk.main()
    finally:
        if not state["quitting"]:
            try:
                httpd.shutdown()
            except Exception:
                pass
            try:
                controller.shutdown()
            except Exception:
                pass
        if advertise:
            clear_runtime(pid=os.getpid())
        try:
            httpd.server_close()
        except Exception:
            pass
    return 0