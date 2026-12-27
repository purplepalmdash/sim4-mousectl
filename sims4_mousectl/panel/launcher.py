"""Launch the graphical configuration panel (local web server + browser or tray)."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import List, Optional

from .. import __version__
from .controller import PanelController
from .server import make_server, server_url

PROG = "sims4-mouse-panel"
TRAY_PROG = "sims4-mouse-tray"

_DESCRIPTION = (
    "Graphical configuration panel for the SteelSeries 'The Sims 4 Gaming Mouse' "
    "(1038:1386): colour picker, Steady / Color Shift / Off effects, CPI and polling rate."
)
_EPILOG = (
    "The panel opens in your browser on http://127.0.0.1:<port>/ and stops with Ctrl-C\n"
    "(or with Quit in the tray menu when running with --tray).\n"
    "Profiles are stored in ~/.config/sims4-mousectl/panel.json."
)


def build_parser(prog: str = PROG, tray_default: bool = False) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=_DESCRIPTION,
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--port", type=int, default=0, help="localhost port (default: pick a free port)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser automatically")
    parser.add_argument("--dry-run", action="store_true", help="run without hardware (nothing is sent to the mouse)")
    parser.add_argument("--config", metavar="PATH", help="profiles file (default: ~/.config/sims4-mousectl/panel.json)")
    parser.add_argument(
        "--tray",
        action="store_true",
        default=tray_default,
        help="run as a resident system-tray icon (GTK3 + Ayatana AppIndicator) instead of only a browser panel",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="with --tray: open the panel in the browser on startup (default for sims4-mouse-panel, not for sims4-mouse-tray)",
    )
    parser.add_argument(
        "--no-reuse",
        action="store_true",
        help="start a new server even if a tray instance is already running",
    )
    parser.add_argument(
        "--lang",
        choices=["en", "zh-CN", "zh-TW", "ja"],
        metavar="CODE",
        help="interface language: en, zh-CN, zh-TW or ja (default: system/browser locale)",
    )
    parser.add_argument("--version", action="version", version=f"{prog} {__version__}")
    return parser


# --------------------------------------------------------------------------- tray interpreter helpers


def _have_gi() -> bool:
    try:
        import gi  # noqa: F401
        return True
    except Exception:
        return False


def _find_gi_python() -> Optional[str]:
    """Find a system Python that has PyGObject (needed only for the tray)."""
    current = os.path.realpath(sys.executable)
    for candidate in (
        "/usr/bin/python3",
        "/usr/bin/python3.13",
        "/usr/bin/python3.12",
        "/usr/bin/python3.11",
        "/usr/bin/python3.10",
        "/usr/local/bin/python3",
    ):
        if not os.path.isfile(candidate) or os.path.realpath(candidate) == current:
            continue
        try:
            result = subprocess.run(
                [candidate, "-c", "import gi"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        except Exception:
            continue
        if result.returncode == 0:
            return candidate
    return None


def _reexec_with_gi(python: str, raw_argv: List[str], entry_name: str) -> None:
    """Replace this process with a system Python able to import gi."""
    lib_dir = str(Path(__file__).resolve().parents[2])
    code = (
        f"import sys; sys.path.insert(0, {lib_dir!r}); "
        f"from sims4_mousectl.panel.launcher import {entry_name} as entry; "
        f"sys.exit(entry({list(raw_argv)!r}))"
    )
    os.execv(python, [python, "-c", code])


# --------------------------------------------------------------------------- main


def _with_lang(url: str, lang: Optional[str]) -> str:
    if not lang:
        return url
    return f"{url}{'&' if '?' in url else '?'}lang={lang}"


def _run(raw_argv: List[str], prog: str, tray_default: bool) -> int:
    args = build_parser(prog=prog, tray_default=tray_default).parse_args(raw_argv)
    entry_name = "main_tray" if tray_default else "main"

    # The tray needs PyGObject/GTK, which the bundled/dev Python may not ship.
    # Seamlessly hand over to the system Python when it has gi.
    if args.tray and not _have_gi():
        python = _find_gi_python()
        if python:
            try:
                _reexec_with_gi(python, raw_argv, entry_name)
            except OSError as exc:
                print(f"{prog}: could not hand over to {python} for tray support: {exc}", file=sys.stderr)

    from . import tray as tray_helpers

    # Reuse a running tray instance's server instead of starting a duplicate.
    can_reuse = (not args.dry_run) and args.port == 0 and not args.config and not args.no_reuse
    if can_reuse:
        existing = tray_helpers.live_tray_url()
        if existing:
            print(f"{prog}: a tray instance is already running — {existing}", flush=True)
            if args.tray:
                if args.open and not args.no_browser:
                    webbrowser.open(_with_lang(existing, args.lang))
            elif not args.no_browser:
                webbrowser.open(_with_lang(existing, args.lang))
            return 0

    controller = PanelController(dry_run=args.dry_run, config_path=args.config)
    try:
        httpd, _token = make_server(controller, port=args.port)
    except OSError as exc:
        print(f"{prog}: error: cannot listen on port {args.port}: {exc}", file=sys.stderr, flush=True)
        return 1
    url = server_url(httpd)
    snapshot = controller.start()
    thread = threading.Thread(target=httpd.serve_forever, name="sims4-panel-http", daemon=True)
    thread.start()

    dev = snapshot["device"]
    print(f"{prog} {__version__}", flush=True)
    print(f"  panel:  {url}", flush=True)
    if dev["online"]:
        fw = f" (firmware {dev['firmware']})" if dev.get("firmware") else ""
        print(f"  device: connected{'' if args.dry_run else ' / ' + str(dev['path'])}{fw}", flush=True)
    else:
        print(f"  device: offline — {dev.get('error') or 'mouse not found'}", flush=True)

    should_open = (not args.no_browser) and (args.open or not args.tray)

    if args.tray:
        try:
            return tray_helpers.run_tray(
                controller, httpd, url, open_browser=should_open, lang=args.lang,
                advertise=can_reuse,
            )
        except tray_helpers.TrayUnavailable as exc:
            print(f"{prog}: system tray unavailable ({exc}); falling back to a browser panel", file=sys.stderr, flush=True)
            should_open = not args.no_browser
        except Exception as exc:  # pragma: no cover - desktop environment specifics
            print(f"{prog}: tray failed ({exc}); falling back to a browser panel", file=sys.stderr, flush=True)
            should_open = not args.no_browser

    print("  press Ctrl-C to stop the panel", flush=True)
    if should_open:
        try:
            webbrowser.open(_with_lang(url, args.lang))
        except Exception:  # pragma: no cover - best effort
            pass
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping panel...", flush=True)
    finally:
        httpd.shutdown()
        httpd.server_close()
        controller.shutdown()
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    return _run(list(sys.argv[1:] if argv is None else argv), PROG, tray_default=False)


def main_tray(argv: Optional[List[str]] = None) -> int:
    """Entry point of ``sims4-mouse-tray`` (resident tray icon, server only)."""
    return _run(list(sys.argv[1:] if argv is None else argv), TRAY_PROG, tray_default=True)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())