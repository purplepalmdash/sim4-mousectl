"""Launch the graphical configuration panel (local web server + browser)."""

from __future__ import annotations

import argparse
import sys
import threading
import time
import webbrowser
from typing import List, Optional

from .. import __version__
from .controller import PanelController
from .server import make_server, server_url

PROG = "sims4-mouse-panel"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description=(
            "Graphical configuration panel for the SteelSeries 'The Sims 4 Gaming Mouse' "
            "(1038:1386): colour picker, Steady / Color Shift / Off effects, CPI and polling rate."
        ),
        epilog=(
            "The panel opens in your browser on http://127.0.0.1:<port>/ and stops with Ctrl-C.\n"
            "Profiles are stored in ~/.config/sims4-mousectl/panel.json."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--port", type=int, default=0, help="localhost port (default: pick a free port)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser automatically")
    parser.add_argument("--dry-run", action="store_true", help="run without hardware (nothing is sent to the mouse)")
    parser.add_argument("--config", metavar="PATH", help="profiles file (default: ~/.config/sims4-mousectl/panel.json)")
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    controller = PanelController(dry_run=args.dry_run, config_path=args.config)
    try:
        httpd, _token = make_server(controller, port=args.port)
    except OSError as exc:
        print(f"{PROG}: error: cannot listen on port {args.port}: {exc}", file=sys.stderr)
        return 1
    url = server_url(httpd)
    snapshot = controller.start()
    thread = threading.Thread(target=httpd.serve_forever, name="sims4-panel-http", daemon=True)
    thread.start()

    dev = snapshot["device"]
    print(f"{PROG} {__version__}")
    print(f"  panel:  {url}")
    if dev["online"]:
        fw = f" (firmware {dev['firmware']})" if dev.get("firmware") else ""
        print(f"  device: connected{'' if args.dry_run else ' / ' + str(dev['path'])}{fw}")
    else:
        print(f"  device: offline — {dev.get('error') or 'mouse not found'}")
    print("  press Ctrl-C to stop the panel")

    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:  # pragma: no cover - best effort
            pass
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping panel...")
    finally:
        httpd.shutdown()
        httpd.server_close()
        controller.shutdown()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())