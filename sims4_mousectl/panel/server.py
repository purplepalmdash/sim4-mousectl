"""Tiny local HTTP server for the configuration panel.

Only binds 127.0.0.1.  All API calls (GET and POST) require the per-session
token that is injected into index.html, so other web pages open in the same
browser cannot drive the mouse through localhost (CSRF / DNS rebinding).
"""

from __future__ import annotations

import json
import re
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.parse import urlparse

from .. import __version__, protocol
from . import state as st
from .controller import PanelController

STATIC_DIR = Path(__file__).resolve().parent / "static"
TOKEN_HEADER = "X-Sims4-Token"
MAX_BODY = 64 * 1024
_SAFE_FILE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}

#: The panel only loads same-origin files; inline styles are used for colours/positions.
CSP_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; "
        "frame-ancestors 'none'"
    ),
}


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class PanelServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: Tuple[str, int], controller: PanelController, token: str):
        self.controller = controller
        self.token = token
        super().__init__(address, PanelHandler)


def _render_index(token: str) -> bytes:
    template = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    html = template.replace("__SIMS4_TOKEN__", token).replace("__SIMS4_VERSION__", __version__)
    return html.encode("utf-8")


def _snapshot_response(controller: PanelController, message: str = None) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"ok": True, "snapshot": controller.snapshot()}
    if message:
        payload["message"] = message
    return payload


class PanelHandler(BaseHTTPRequestHandler):
    server_version = "Sims4MousePanel/" + __version__
    protocol_version = "HTTP/1.1"

    # -- helpers ---------------------------------------------------------

    @property
    def controller(self) -> PanelController:
        return self.server.controller  # type: ignore[attr-defined]

    @property
    def token(self) -> str:
        return self.server.token  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003 - stdlib API
        if os_debug():
            sys.stderr.write("[panel] " + (fmt % args) + "\n")

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").lower()
        hostname = host.rsplit(":", 1)[0] if not host.startswith("[") else host.split("]")[0] + "]"
        return hostname in ("127.0.0.1", "localhost", "[::1]")

    def _authorized(self) -> bool:
        supplied = self.headers.get(TOKEN_HEADER) or ""
        return secrets.compare_digest(supplied, self.token)

    def _send_bytes(self, status: int, body: bytes, content_type: str, extra_headers=None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if status >= 400:
            # We may not have drained the request body; do not reuse the connection.
            self.close_connection = True
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except BrokenPipeError:
                    pass
            return
        self._send_bytes(status, body, "application/json; charset=utf-8")

    def _error(self, status: int, message: str) -> None:
        self._send_json(status, {"ok": False, "error": message})

    # -- GET -------------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 - stdlib API
        if not self._host_ok():
            self._error(400, "invalid Host header")
            return
        path = urlparse(self.path).path
        try:
            if path in ("/", "/index.html"):
                self._send_bytes(200, _render_index(self.token), CONTENT_TYPES[".html"], CSP_HEADERS)
                return
            if path.startswith("/static/"):
                self._serve_static(path[len("/static/"):])
                return
            if path == "/api/state":
                if not self._authorized():
                    self._error(403, "missing or invalid token")
                    return
                self._send_json(200, _snapshot_response(self.controller))
                return
            self._error(404, "not found")
        except BrokenPipeError:  # browser closed the tab early
            pass
        except Exception as exc:  # pragma: no cover - last resort
            self._error(500, f"internal error: {exc}")

    def _serve_static(self, name: str) -> None:
        if not _SAFE_FILE.match(name):
            self._error(404, "not found")
            return
        target = (STATIC_DIR / name).resolve()
        if target.parent != STATIC_DIR.resolve() or not target.is_file():
            self._error(404, "not found")
            return
        content_type = CONTENT_TYPES.get(target.suffix.lower(), "application/octet-stream")
        self._send_bytes(200, target.read_bytes(), content_type)

    # -- POST ------------------------------------------------------------

    def do_POST(self) -> None:  # noqa: N802 - stdlib API
        if not self._host_ok():
            self._error(400, "invalid Host header")
            return
        if not self._authorized():
            self._error(403, "missing or invalid token")
            return
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if content_type != "application/json":
            self._error(415, "Content-Type must be application/json")
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self._error(413, "request body too large or invalid")
            return
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, ValueError):
            self._error(400, "invalid JSON body")
            return
        if not isinstance(body, dict):
            self._error(400, "JSON body must be an object")
            return

        try:
            path = urlparse(self.path).path
            payload = self._dispatch(path, body)
            self._send_json(200, payload)
        except ApiError as exc:
            self._error(exc.status, exc.message)
        except st.StateError as exc:
            self._error(400, str(exc))
        except BrokenPipeError:  # pragma: no cover
            pass
        except Exception as exc:  # pragma: no cover - last resort
            self._error(500, f"internal error: {exc}")

    def _dispatch(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        ctrl = self.controller
        if path == "/api/state":
            if "state" not in body:
                raise ApiError(400, "missing 'state'")
            snap = ctrl.apply_state(body["state"])
            return {"ok": True, "snapshot": snap}
        if path == "/api/live-preview":
            if not isinstance(body.get("on"), bool):
                raise ApiError(400, "'on' must be a boolean")
            snap = ctrl.set_live_preview(body["on"])
            return _snapshot_response(ctrl, "Live preview " + ("on" if snap["live_preview"] else "off"))
        if path == "/api/save":
            snap = ctrl.save()
            if snap["device"]["online"]:
                msg = "Saved to mouse flash"
            else:
                msg = "Device offline - could not write to flash"
            return {"ok": True, "message": msg, "snapshot": snap}
        if path == "/api/revert":
            snap = ctrl.revert()
            return _snapshot_response(ctrl, "Reverted to the last saved settings")
        if path == "/api/reconnect":
            snap = ctrl.reconnect()
            msg = "Reconnected" if snap["device"]["online"] else "Still offline: " + (snap["device"]["error"] or "no device")
            return {"ok": True, "message": msg, "snapshot": snap}
        if path == "/api/profiles/select":
            snap = ctrl.select_profile(body.get("name"))
            return _snapshot_response(ctrl, f"Profile: {snap['current_profile']}")
        if path == "/api/profiles/new":
            snap = ctrl.new_profile(body.get("name"))
            return _snapshot_response(ctrl, f"Created profile: {snap['current_profile']}")
        if path == "/api/profiles/delete":
            snap = ctrl.delete_profile(body.get("name"))
            return _snapshot_response(ctrl, "Profile deleted")
        raise ApiError(404, "unknown API endpoint")

    def do_HEAD(self) -> None:  # noqa: N802 - stdlib API
        self.do_GET()


def os_debug() -> bool:
    import os
    return bool(os.environ.get("SIMS4_PANEL_DEBUG"))


def make_server(
    controller: PanelController,
    host: str = "127.0.0.1",
    port: int = 0,
) -> Tuple[PanelServer, str]:
    """Create the server (not started) bound to localhost; returns (httpd, token)."""
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("the panel only listens on loopback")
    token = secrets.token_urlsafe(24)
    httpd = PanelServer((host, port), controller, token)
    return httpd, token


def server_url(httpd: PanelServer) -> str:
    host, port = httpd.server_address[0], httpd.server_address[1]
    return f"http://127.0.0.1:{port}/"