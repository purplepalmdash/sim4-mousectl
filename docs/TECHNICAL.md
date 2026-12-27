# Technical reference

Companion documents: `docs/protocol.md` (protocol reverse-engineering notes),
`docs/IMPLEMENTATION.md` (what was built), `docs/TESTING.md` (verification) and
`docs/RELEASE.md` (packaging).

## 1. Device and transport

| Property | Value |
| --- | --- |
| USB ID | `1038:1386` (SteelSeries ApS, “The Sims 4 Gaming Mouse”) |
| Tested firmware | `1.50` (query reply `50 01` → minor BCD `50`, major `01`) |
| USB speed | full speed, bcdDevice 1.50 |
| Config interface | interface 0, vendor HID usage page `0xFFC0`, usage `0x0001` |
| Input / output reports | 32 bytes each (no report ID inside the descriptor) |
| Driver | generic `usbhid` + `hidraw` (`/dev/hidrawN`) |
| Mouse interface | interface 1 (boot mouse, endpoint 0x82, `bInterval = 2` ms → 500 Hz ceiling) |
| Keyboard interface | interface 2 (media keys) |

### Frame format

`sims4_mousectl.protocol.make_frame()` builds the 33-byte buffer written to
`/dev/hidrawN`:

```
byte 0        report ID = 0x00 (required by hidraw; stripped by the kernel)
byte 1        command
byte 2        selector / argument
byte 3..31    parameters, zero padded to the 32-byte output report
```

Observation with `usbmon` (`/sys/kernel/debug/usb/usbmon/3u`) shows each write as
one HID `SET_REPORT` control transfer carrying the 32 payload bytes, e.g.
`07 00 33 66 ff 00 …` for colour `#3366ff`.

### Command table

| Command | Frame (report ID stripped) | Status |
| --- | --- | --- |
| LED colour | `07 00 RR GG BB` + zero padding | verified visually and on the wire |
| End sequence / commit steady colour | 32 × `00` (33 zero bytes with report ID) | verified |
| Save to flash | `09 00` | verified (green survived a replug) |
| Firmware query | `10 00` → reply `50 01` on interrupt-IN 0x81 | verified |
| CI / resolution preset | `03 00 LL` — LL 1/2/3/4 = 1600/1200/800/400 DPI | descriptor-derived |
| Polling rate | `04 00 LL` — LL 2/3/4 = 500/250/125 Hz | descriptor-derived; 125 Hz measured at 124.4 Hz |
| Reset | `01 00` — device re-enumerates | never sent by the tool |

`LL` for DPI comes from the Engine UI mapping (`configuration.js`): `static_resolution_values
[4,3,2,1]` ↔ `static_resolution_display_values [400,800,1200,1600]` and the default
settings (`resolution_1: 1` ↔ `raw_cpi: 1600`).  Polling levels come from the vendor
descriptor (`values 0x01..0x04`) and Engine UI (`level 4 → 125`, `3 → 250`, `2 → 500`,
default `1000`); the mouse is a full-speed device with a 2 ms endpoint interval, so the
panel only offers 125/250/500 like Engine's Sims 4 page.  Both commands are written as
one frame without a trailing stop frame, as in Engine's descriptor.

### Firmware query

The reply is two bytes `[minor_bcd, major]`; `parse_firmware(b"\x50\x01") == "1.50"`.
No readback exists for lighting settings (attempts to use Engine's `18 00` read
request returned no data on the interrupt-IN endpoint).

## 2. Host-side lighting engine

### Steady state

```
write(led_color_frame(rgb))   # 00 07 00 rr gg bb ... (33 bytes)
write(stop_sequence_frame())  # 33 zero bytes
```

The two writes are separated by `COMMAND_DELAY = 10 ms` (descriptor:
`time-between-commands = 10`).  `off` uses `(0, 0, 0)`.

### Color Shift streaming

The vendor descriptor defines a sequence template
`report_id=00 command=07 selector=00 red=00 green=00 blue=00` with rewrite
instructions `((11 0) (12 1) (13 2))`: for tuple `[R,G,B]` of each step, bytes 11/12/13
of the serialized 33-byte chunk get R/G/B.  Disassembly of `SSEdevice.dll`'s
`Sequence::RewriteTemplate` and `Sequence::Step` confirmed the byte mapping, and
`Sequencer::StepLoop` sleeps **100 ms** between steps.  After the Engine HID handler
strips the device-chunk header, every step is a normal `07 00 RR GG BB` report.

`effects.make_shift(stops, period)` produces the colour function
`gradient_at(stops, (t mod period) / period)` with cyclic linear RGB interpolation
(closed lists whose first stop equals the last are treated as one path without an
extra closing segment; this keeps the `spectrum` preset's black gaps evenly spaced).
`PanelController._start_effect_locked()` runs a daemon thread that writes
`led_color_frame(scale(gradient_at(...), brightness_factor))` at a monotonic
`started + i * 0.1 s` schedule, so drift does not accumulate.  Stopping sets an event
and joins the thread (timeout 1.5 s) before any static frame is written.

Presets (same colour stops as Engine's `color_sequences` rows for this mouse):

| Preset | Stops | Period |
| --- | --- | --- |
| `aurora` | (255,0,225) → (255,234,0) → (0,204,255) → loop | 22 s |
| `ember` | (255,77,0) ↔ (255,234,0) | 22 s |
| `ocean` | (59,209,255) → (140,0,255) → (0,204,255) → loop | 22 s |
| `spectrum` | black/red/black/yellow/black/green/black/cyan/black/blue/black/magenta/black | 22 s |
| `custom` | `custom_colors` (2–6 stops, UI edits 3) | 8 s |

CLI-only effects: `breathe` (cosine level between `--min-brightness` 0.08 and
`--max-brightness` 1.0, 50 ms interval, 2.4 s period) and `rainbow` (HSV hue cycle,
0.1 s interval, 8 s period).  Both are implemented on top of the same colour frame.

Brightness mapping in the panel: `low = 0.35`, `medium = 0.65`, `high = 1.0`
(`scale_rgb` multiplies and rounds; e.g. 255 → 166 at medium).  The firmware has no
brightness command.

### Timing and throughput

* command spacing: 10 ms (`protocol.COMMAND_DELAY`), enforced inside `_write_raw`
  for real transports;
* colour-shift frame interval: 100 ms (measured jitter ≤ 0.2 ms in `usbmon`, see
  `docs/TESTING.md`);
* CLI effects allow `--repeat` / `--duration`; panel animation stops when the
  process exits or another effect/steady/off state is applied;
* CPU use is negligible (one Python timer thread; 10 writes/s of 33 bytes).

## 3. Concurrency model (`panel/controller.py`)

* `_state_lock` – `RLock` guarding `state`, `saved_state`, `profiles`,
  `profile_name`, `live_preview`, `_applied_state` and the effect-thread handles.
* `_io_lock` – `RLock` guarding `transport`, `online`, `last_error` and every HID
  write/read.  Lock order is `_state_lock → _io_lock`.
* Effect thread (`sims4-panel-effect`) takes only `_io_lock` per write; it checks
  `stop_event.wait(wait)` between frames.  Stopping happens under `_state_lock`
  (event set + join) and never while holding `_io_lock`, so no lock inversion.
* `apply_state()` computes a diff against `_applied_state`:
  lighting fields → `_apply_lighting_locked`; changed `cpi` → `resolution_frame`;
  changed `polling` → `polling_rate_frame`.  If `_applied_state` is `None`
  (startup, reconnect, live preview re-enabled, save/revert) a full apply runs.
* If any write fails, `_write_raw()` closes the transport, sets `online = False`,
  stores `last_error`; `_applied_state` becomes `None` so a later reconnect or state
  change performs a full apply.  `apply_state()` still persists the requested state
  so the UI can show it and retry later.
* `save()` only copies the state into `saved_state` when the device is online;
  `revert()` falls back to the previous `saved_state` if loading a corrupt file.

## 4. Local HTTP server

* `ThreadingHTTPServer`, `daemon_threads`, `allow_reuse_address`, loopback binding.
* Every request checks the `Host` header (`127.0.0.1`, `localhost`, `[::1]`).
* `/api/*` requires `X-Sims4-Token`; the random token is injected into `index.html`
  (`<meta name="sims4-token">`) and compared with `secrets.compare_digest`.
* POST requires `Content-Type: application/json`, `Content-Length` 0..64 KiB; JSON
  must decode to an object; errors are `{"ok": false, "error": "..."}` with an
  appropriate status (400/403/404/413/415/500).  Error responses set `Connection:
  close` and `close_connection = True` so an undrained body cannot be parsed as a
  next request.
* Responses: `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer`; HTML additionally carries CSP
  `default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline';
  script-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none';
  frame-ancestors 'none'`.
* Static serving only for `/static/<name>` matching `^[A-Za-z0-9][A-Za-z0-9._-]*$`
  and resolving inside `static/`.

## 5. Persistence formats

### `~/.config/sims4-mousectl/panel.json` (or `$XDG_CONFIG_HOME/...`)

```json
{
  "version": 1,
  "profiles": {
    "The Sims 4 Config": {
      "effect": "steady", "color": [255, 0, 0], "brightness": "high",
      "preset": "aurora", "custom_colors": [[255,0,0],[255,220,0],[0,200,255]],
      "cpi": 1600, "polling": 500
    }
  },
  "current": "The Sims 4 Config",
  "saved": { "... same shape ..." }
}
```

Written atomically (`panel.json.tmp` → `fsync` → `os.replace`).  Invalid or
unknown profiles are skipped on load; a corrupt file falls back to defaults without
crashing the panel.  `saved` is the flash-committed snapshot used by REVERT.

### Browser storage

`localStorage["sims4-panel-history"]` – up to 9 recent steady colours as `#rrggbb`
(UI convenience only).

## 6. Packaging internals (`.deb`)

`scripts/build-deb.sh` stages everything under a temp dir, normalises permissions,
generates `DEBIAN/control` from `packaging/deb/control.in`, installs maintainer
scripts and a `md5sums` list, then calls `dpkg-deb --root-owner-group -Zxz --build`.
Payload:

| Path | Content |
| --- | --- |
| `/usr/bin/sims4-mousectl`, `/usr/bin/sims4-mouse-panel`, `/usr/bin/sims4-mouse-tray` | thin wrappers adding `/usr/lib/sims4-mousectl` to `sys.path` (override with `SIMS4_MOUSECTL_LIB` for testing) |
| `/usr/lib/sims4-mousectl/sims4_mousectl/…` | Python package including `panel/static/*` (HTML/CSS/JS + `locale-{en,zh-CN,zh-TW,ja}.json`) |
| `/usr/lib/udev/rules.d/60-sims4-mouse.rules` | hidraw `uaccess`/`plugdev` permissions for `1038:1386` |
| `/usr/share/applications/sims4-mouse-panel.desktop` | menu entry “Sims 4 Mouse Panel” → `/usr/bin/sims4-mouse-tray --open` (opens panel + tray) |
| `/usr/share/applications/sims4-mouse-tray.desktop` | menu entry “Sims 4 Mouse Tray” → `/usr/bin/sims4-mouse-tray` (tray only) |
| `/usr/share/icons/hicolor/scalable/apps/sims4-mouse-panel.svg` | original Plumbob icon |
| `/usr/share/doc/sims4-mousectl/` | READMEs, CHANGELOG, protocol/implementation/technical/testing/release docs, copyright, `changelog.gz` |

Maintainer scripts: `postinst` reloads udev rules and triggers hidraw + desktop
database; `postrm` does the same on remove/purge.  `Recommends` lists `python3-gi` and
`gir1.2-ayatanaappindicator3-0.1` so `apt install` pulls in the tray dependencies (the CLI
and panel work without them).

## 7. Tray front-end, single instance and autostart (v1.2.0)

* **Bindings** — `sims4_mousectl/panel/tray.py` imports `gi` lazily inside `run_tray()`:
  GTK 3, `AyatanaAppIndicator3 0.1` (fallback `AppIndicator3 0.1`).  Missing typelibs raise
  `TrayUnavailable`; the launcher then falls back to the normal browser panel.
* **Interpreter hand-over** — when the current Python cannot `import gi`, `launcher.py` tests
  `/usr/bin/python3`, `/usr/bin/python3.13 … .10`, `/usr/local/bin/python3` by running
  `python -c "import gi"` and `os.execv`s into `launcher.main_tray` with
  `sys.path.insert(0, <dir containing sims4_mousectl>)` and the original argument list.
* **Indicator** — AppIndicator id `sims4-mouse-panel`, icon name `sims4-mouse-panel`, category
  `APPLICATION_STATUS`.  Icon theme path is the first directory that actually contains
  `sims4-mouse-panel.svg` (repo `packaging/`, `/usr/share/icons/hicolor/scalable/apps`,
  `~/.local/share/icons/hicolor/scalable/apps`).  Observed on Ubuntu GNOME: the indicator is
  registered with `org.kde.StatusNotifierWatcher` as
  `:1.x@/org/ayatana/NotificationItem/sims4_mouse_panel`; the menu is exported through
  `com.canonical.dbusmenu` at `/org/ayatana/NotificationItem/sims4_mouse_panel/Menu`
  (items: Open Control Panel, status, separator, Quick Lighting submenu, separator,
  Start on Login check item, separator, Quit).
* **Status refresh** — a `GLib.timeout_add_seconds(3, …)` callback updates the disabled menu
  item label and the indicator title from `controller.snapshot()["device"]`.
* **Quick Lighting** — each item merges its patch into the active state
  (`controller.snapshot()["state"]`), enables live preview if it was off and calls
  `controller.apply_state()`; the existing controller diff logic sends only the needed HID
  frames (e.g. steady colour frame + stop frame, or starts the 10 Hz stream for Color Shift).
* **Lifecycle** — `Open Control Panel` calls `webbrowser.open(url)`; `Quit` (menu, SIGINT,
  SIGTERM, SIGHUP) calls `httpd.shutdown()` (HTTP thread stops within ~0.5 s),
  `controller.shutdown()` (stops the effect thread, closes the device), removes the runtime
  file and leaves `Gtk.main()`; `main()` finally closes the server socket.  The LED stays at
  the last colour shown.
* **Runtime URL file** — `$XDG_RUNTIME_DIR/sims4-mousectl/sims4-mousectl-tray.json` (fallback
  `~/.cache/sims4-mousectl/…`) written atomically as `{"pid", "url", "version"}`.  The reuse
  check in `launcher._run()` only applies to default invocations (port 0, no `--config`,
  no `--dry-run`, no `--no-reuse`): PID alive (`os.kill(pid, 0)`) + TCP connect to the URL
  within 0.25 s.  `clear_runtime(pid)` only removes its own entry.
* **Autostart** — `~/.config/autostart/sims4-mouse-tray.desktop` (`$XDG_CONFIG_HOME` respected)
  written atomically by `enable_autostart()` / removed by `disable_autostart()`.  `Exec` is
  `sims4-mouse-tray` from `PATH` when available, otherwise the checkout `bin/sims4-mouse-tray`
  (quoted if it contains spaces); `X-GNOME-Autostart-enabled=true`.
* **Desktop entries** — see §6 payload table; categories are `Settings;HardwareSettings;`
  (validated with `desktop-file-validate`).

## 8. Failure modes and limits

* **No device / unplugged** – panel shows “Device offline”, offers RECONNECT; CLI
  prints the `MouseNotFoundError` / permission hint and exits 1.
* **Permission denied** – hidraw nodes are `root:plugdev` by default; install the
  udev rule (`install.sh` or the `.deb`) or run with `sudo`.
* **Aborted sequences** – sending a colour frame with RGB all zero immediately after
  an interrupted sequence can leave the LED dark until the all-zero stop frame and a
  fresh colour frame are sent; the tool always sends the stop frame after steady
  colours.
* **No hardware readback** – lighting state cannot be read from the mouse; the
  panel's `saved_state` and profile file are the source of truth for REVERT and the
  on-screen state.
* **Animation requires the host** – color shift is streamed; it stops (LED holds
  the last colour) when the panel/CLI process exits.
* **Not implemented** – button remapping/macros (driver-level on Windows) and
  hardware brightness (not present in the vendor descriptor for this mouse).
* **Tray availability** – needs PyGObject/GTK3 + Ayatana AppIndicator and a running
  StatusNotifierWatcher (GNOME AppIndicator extension, KDE, etc.).  On desktops without a
  system tray the indicator simply does not appear; use the browser panel instead (the
  launcher falls back automatically only when the libraries are missing).
* **Unverified commands** – CPI levels and the 250/500 Hz polling settings follow
  the vendor descriptor and Engine UI mapping; only 125 Hz was measured directly
  (124.4 Hz) and the 500 Hz measurement was inconclusive due to movement gaps.

> AI生成

## 9. Internationalisation (i18n, v1.3.0)

* **Locale files** — `panel/static/locale-<code>.json` for `en`, `zh-CN`, `zh-TW`, `ja`
  (nested dictionaries; `meta.name` holds the native language name, `tray.*` the tray strings,
  `presets.<name>.label|summary` preset names, the rest the web panel).  Served as
  `application/json` by the static handler (`CONTENT_TYPES[".json"]`) through the same path
  whitelist as CSS/JS.
* **Browser lookup** — `t(key, vars)` walks the nested object, falls back to the loaded English
  dictionary and finally to the key itself; `{name}`-style placeholders are substituted from
  `vars`.  `normalizeLocale()` maps `zh_TW/zh-HK/zh-MO/zh-Hant*` → `zh-TW`, other `zh*` → `zh-CN`,
  `ja*` → `ja`, `en*` → `en`.  Initial locale: `?lang=` → `localStorage["sims4-lang"]` →
  `navigator.languages` → `en`.  `setLocale()` loads (and caches) the JSON, stores the choice,
  updates `<html lang>`, runs `applyStaticTranslations()` (text / HTML / title / aria variants,
  including SVG `<title>` and hotspot labels) and rebuilds the JS-generated controls.
* **Tray lookup** — `tray.detect_locale()` scans `LANGUAGE` (a colon-separated priority list),
  `LC_ALL`, `LC_MESSAGES`, `LANG`, normalising each part; `make_translator(lang=None)` loads the
  locale JSON and returns a `t(key, vars)` closure with English fallback and a `.locale`
  attribute.  `--lang` overrides detection for both the tray labels and `?lang=` appended to
  panel URLs opened by the launcher/tray.  The autostart desktop entry includes
  `Name[zh_CN]`, `Name[zh_TW]`, `Name[ja]` (plus English) and matching comments.  The runtime
  URL file is only written by default single-instance trays (`advertise` flag), so `--dry-run`,
  custom `--config`, explicit `--port` or `--no-reuse` instances cannot clobber it.
* **Packaging** — locale JSON files travel inside the Python package (no extra packaging step);
  desktop templates carry `Name[zh_CN|zh_TW|ja]` / `Comment[zh_CN|zh_TW|ja]`.
* **Validation** — unit tests flatten each locale and compare keys/placeholders against English;
  the Playwright smoke test switches the live page through all four languages and reloads.
* **README translations** — nine Markdown editions (`README.md` zh-CN, `README.zh-TW.md`,
  `README.en.md`, `README.ja.md`, `README.fr.md`, `README.es.md`, `README.pt.md`,
  `README.ru.md`, `README.ar.md`) each carry a navigation line linking to the other eight;
  `tests/test_docs.py` verifies that every edition exists, links to all other languages and has
  no broken local relative links.  `scripts/build-deb.sh` ships all of them under
  `/usr/share/doc/sims4-mousectl/`.

> AI生成
