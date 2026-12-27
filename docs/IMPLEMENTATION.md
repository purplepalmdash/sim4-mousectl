# Implementation notes (v1.4.0)

This document describes **what** was built for `sims4-mousectl` / `sims4-mouse-panel`
and how it maps to the reference: SteelSeries Engine 3.2.6's “The Sims 4 Config”
screen (announced in the SteelSeries tech blog post *“What's New in Engine 3.2.6”*,
2014-07-28).

## 1. Goal and scope

The target device is the **SteelSeries “The Sims 4 Gaming Mouse”**, USB ID `1038:1386`
(one RGB LED zone on the Plumbob logo and scroll wheel, four CPI levels, three usable
polling rates).  The project gives Linux users two entry points:

1. **`sims4-mousectl`** – dependency-free CLI + Python library (v1.0.0).
2. **`sims4-mouse-panel`** – a dedicated graphical configuration panel (v1.1.0, current 1.1.1),
   opened by `sims4-mouse-panel` or `sims4-mousectl gui`, that mirrors the layout and
   behaviour of the Windows Engine 3.2.6 configuration screen.

Everything is written in Python (≥ 3.10) using only the standard library for the
backend; the UI is a same-origin HTML/CSS/JS single-page app served by the tool on
`127.0.0.1`.  No browser framework, web font or CDN is used, so it works offline.

## 2. Reference mapping (Engine 3.2.6 → this project)

| Engine 3.2.6 “The Sims 4 Config” | This project | Status |
| --- | --- | --- |
| Dark window, orange accent, sidebar of configurations, actions column, mouse diagram with TOP/LEFT views and B1–B5/LED hotspots, right column with CPI dial and polling-rate graph, bottom bar with CONFIGS / LIVE PREVIEW ON / REVERT / SAVE | Same structure, original SVG artwork and CSS, server-rendered static assets | Implemented |
| One RGB zone | Single LED zone (Plumbob logo + scroll wheel glow in the illustration) | Implemented |
| Steady colour + colour picker (saturation/value square, hue strip, RGB/hex fields, recent colours) | LED dialog with SV square, hue bar, R/G/B inputs, hex input, 9 recent colours (localStorage) | Implemented |
| 5 presets of ColorShift | 4 presets recreated from Engine's `color_sequences` gradients (`aurora`, `ember`, `ocean`, `spectrum`) + `custom` (2–6 user colour stops, 3 editable in UI) = 5 options | Implemented |
| Off | `Off` effect sends black + stop frame | Implemented |
| Brightness (low/medium/high in the LED widget) | Software brightness scaling (35 % / 65 % / 100 % of RGB, because the firmware has no brightness command) | Implemented, labelled “software-scaled” |
| 4 CPI levels 400 / 800 / 1200 / 1600 | Circular CPI gauge, click the ring, arrow buttons or ←/→ keys; sends `03 00 level` | Implemented (descriptor-derived) |
| Polling rate 125 / 250 / 500 Hz | Waveform graph + 3-stop slider; sends `04 00 level` | Implemented (125 Hz measured on hardware; 250/500 descriptor-derived) |
| Application menu / resident tray icon | Two menu entries: “Sims 4 Mouse Panel” (opens panel + tray) and “Sims 4 Mouse Tray”; tray menu with Open Control Panel, status, Quick Lighting, Start on Login, Quit | Implemented (v1.2.0) |
| Multi-language UI | English, 简体中文, 繁體中文, 日本語 for the web panel, tray menu and desktop entries; auto-detect + live switcher + `?lang=` / `--lang` override | Implemented (v1.3.0) |
| Rebind 5 buttons + macros | ACTIONS list and B1–B5 hotspots for parity, **no remapping** | Intentionally not implemented (driver-level feature; Linux remapping belongs to the OS input layer, e.g. `input-remapper`) |
| Multiple configurations | Named profiles saved to `~/.config/sims4-mousectl/panel.json`; NEW / switch / delete | Implemented |
| LIVE PREVIEW ON, REVERT, SAVE | Live preview toggle (staged edits when off), REVERT to last saved snapshot, SAVE writes flash (`09 00`) | Implemented |

## 3. Repository layout

```
bin/
  sims4-mousectl            source-checkout launcher (CLI)
  sims4-mouse-panel         source-checkout launcher (GUI panel)
  sims4-mouse-tray          source-checkout launcher (resident tray icon)
sims4_mousectl/
  protocol.py               33-byte HID frames, command constants, DPI/polling maps
  colors.py                 color parsing, HSV/RGB math
  effects.py                gradients, presets, breathe/rainbow, timing planning
  device.py                 hidraw discovery + transport (+ dry-run transport)
  cli.py                    argparse CLI (color/off/preset/shift/breathe/rainbow/save/info/list/gui)
  panel/
    state.py                profile schema, validation, defaults, preset summaries
    controller.py           PanelController: HID I/O, effect thread, diff apply, profiles
    server.py               ThreadingHTTPServer on 127.0.0.1, token + Host checks, CSP
    launcher.py             `sims4-mouse-panel` / `sims4-mouse-tray` arguments, server lifecycle, tray hand-over
    tray.py                 GTK3 + Ayatana AppIndicator tray icon, quick lighting, autostart, runtime URL file, tray i18n
    static/
      index.html            panel markup + original mouse SVG artwork
      app.css               dark/orange theme, responsive rules
      app.js                state sync, picker, presets, gauge, slider, profiles, dialog, i18n
      locale-en.json        UI + tray strings (English, fallback)
      locale-zh-CN.json     简体中文
      locale-zh-TW.json     繁體中文
      locale-ja.json        日本語
packaging/
  sims4-mouse-panel.svg     app icon (original Plumbob mark)
  sims4-mouse-panel.desktop.in   "Sims 4 Mouse Panel" entry (tray + browser)
  sims4-mouse-tray.desktop.in    "Sims 4 Mouse Tray" entry (tray only)
  launchers/                /usr/bin wrappers for the .deb (CLI, panel, tray)
  deb/                      control, postinst, postrm, copyright templates
scripts/
  build-deb.sh              builds dist/sims4-mousectl_<ver>_all.deb
  build-release.sh          builds .deb + source tarball + SHA256SUMS
  ui_smoke.py               headless-Chromium end-to-end UI checks (42 checks)
  hw_verify.py              real-hardware usbmon wire verification (11 checks)
udev/60-sims4-mouse.rules   udev rule granting the seat user access to hidraw
install.sh                  source-tree installer (udev + launchers + desktop entries)
tests/                      106 unittest cases (no hardware, no browser needed)
docs/                       protocol, implementation, technical, testing, release notes
README.*.md                 9 language editions (zh-CN, zh-TW, en, ja, fr, es, pt, ru, ar) with cross-links
```

## 4. Panel architecture

```
Browser (127.0.0.1)                                Python process (sims4-mouse-panel)
┌──────────────────────────┐   GET /index.html   ┌──────────────────────────────────┐
│ index.html + app.css/js  │◄────────────────────│ panel.server (ThreadingHTTPServer)│
│ · state mirror (S)       │   GET /api/state    │   token check + Host check + CSP  │
│ · optimistic edits       │◄────────────────────│   JSON API routes                 │
│ · 80 ms LED preview loop │   POST /api/...     │                 │                 │
└──────────────────────────┘────────────────────►│                 ▼                 │
                                                  │ panel.controller (PanelController)│
                                                  │  state/profiles  │  effect thread  │
                                                  │  _state_lock     │  _io_lock       │
                                                  └────────┬─────────┴────────┬────────┘
                                                           │                  │
                                           ~/.config/sims4-mousectl/panel.json
                                                           │                  ▼
                                                           │        /dev/hidrawN (interface 0, 0xFFC0)
                                                           └─ firmware 1.50, 1038:1386
```

### 4.1 State model (`panel/state.py`)

A profile state is a small JSON object, strictly validated by `normalize_state()`:

| Field | Values | Notes |
| --- | --- | --- |
| `effect` | `steady`, `colorshift`, `off` | lighting mode |
| `color` | `[r, g, b]` 0–255 | steady colour (also used as the base for history) |
| `brightness` | `low`, `medium`, `high` | software factor 0.35 / 0.65 / 1.0 |
| `preset` | `aurora`, `ember`, `ocean`, `spectrum`, `custom` | used when `effect = colorshift` |
| `custom_colors` | 2–6 × `[r,g,b]` | stops for the custom gradient (UI edits 3) |
| `cpi` | 400, 800, 1200, 1600 | level byte 4, 3, 2, 1 |
| `polling` | 125, 250, 500 | level byte 4, 3, 2 |

Unknown fields and wrong types are rejected (`StateError` → HTTP 400) rather than
silently coerced.  `lighting_signature()` gives a tuple of the five lighting fields
used by the controller to decide whether lighting must be re-applied.

### 4.2 Controller (`panel/controller.py`)

* **Transports** – `HidrawTransport` (real `/dev/hidrawN`) or `DryRunTransport`
  (`--dry-run`; records frames for tests, never touches hardware).  A failed write
  closes the transport, marks the device offline and records `last_error`; later
  writes / `/api/reconnect` try to re-open it.
* **Locking** – `_state_lock` (RLock) serialises state changes, profile operations
  and effect restarts; `_io_lock` serialises all HID writes.  Lock order is always
  `_state_lock → _io_lock`; the effect thread only takes `_io_lock`, so stopping it
  from a state operation cannot deadlock.
* **Lighting application** – `_apply_lighting_locked()`:
  * `steady`: `07 00 RR GG BB` then the all-zero stop frame;
  * `off`: `07 00 00 00 00` then the stop frame;
  * `colorshift`: daemon thread streaming gradient frames every 100 ms, brightness
    scaled per frame; `_stop_effect_locked()` sets the event and joins the thread
    before static frames are written.
* **Diff application** – `apply_state()` compares the new state with
  `_applied_state` and only sends what changed: lighting, CPI frame, polling frame.
  Switching a profile or enabling live preview does a full apply
  (lighting + CPI + polling).
* **Live preview** – when off, state edits are stored locally and no HID frames are
  written; effect streaming stops and freezes the LED at its last colour.  Turning
  it on (or pressing SAVE / REVERT) re-applies the current state.
* **Save / Revert** – SAVE applies the current state, writes `09 00` and copies the
  state into `saved_state` (the flash-committed snapshot) only if the device is
  online.  REVERT restores `saved_state` into the active profile and applies it.
* **Profiles** – `profiles: {name: state}`, `current` and `saved` are persisted to
  JSON (atomic write via temp file + `os.replace`) after every change.  Default
  profile name is `The Sims 4 Config`.  NEW copies the current state, names it
  `Custom` / `Custom 2` / … unless a name is supplied; the active profile cannot be
  deleted.
* **Startup** – loads profiles, opens the device, queries firmware, and (if live
  preview is on) applies the active profile.
* **Reconnect** – closes/reopens the transport, re-reads firmware and re-applies
  when live preview is on.

### 4.3 HTTP API (`panel/server.py`)

| Method & path | Body | Effect |
| --- | --- | --- |
| `GET /` | – | serves `index.html` with the session token and version injected |
| `GET /static/<file>` | – | serves whitelisted panel assets |
| `GET /api/state` | – | `{ok, snapshot}` |
| `POST /api/state` | `{"state": {...}}` | validate + apply (respects live preview) |
| `POST /api/live-preview` | `{"on": bool}` | toggles live preview (applies state when on) |
| `POST /api/save` | `{}` | apply + flash save + update saved snapshot |
| `POST /api/revert` | `{}` | restore last saved snapshot |
| `POST /api/reconnect` | `{}` | reopen device, re-read firmware, re-apply |
| `POST /api/profiles/select` | `{"name": "..."}` | switch profile + full apply |
| `POST /api/profiles/new` | `{"name": null\|"..."}` | create profile (copy of current state) |
| `POST /api/profiles/delete` | `{"name": "..."}` | delete a non-active profile |

`snapshot` contains: `state`, `saved_state`, `profiles`, `current_profile`,
`live_preview`, `applied`, `device{online,path,dry_run,firmware,error}`,
`presets` (labels, gradient stops, periods), `choices`, `brightness_factors`,
`custom_color_limits`.

**Security hardening** (a local web page can reach localhost):

* binds only to `127.0.0.1` (or `localhost`/`::1` via `make_server`);
* validates the `Host` header (`127.0.0.1` / `localhost` / `[::1]`) to defeat DNS
  rebinding;
* injects a random per-session token into `index.html`; every `/api/*` GET/POST
  requires `X-Sims4-Token` (constant-time compare → 403 otherwise); cross-origin
  pages cannot read the token;
* POST requires `Content-Type: application/json`, rejects bodies > 64 KiB, parses
  JSON strictly; error responses close the connection and do not reuse it;
* CSP `default-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors
  'none'` plus `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`,
  `Cache-Control: no-store`;
* path whitelist for `/static/` (no traversal, no directory listing);
* the UI renders profile names with `textContent` (no HTML injection) and builds
  CSS gradients only from validated numeric colour arrays.

### 4.4 Front-end (`static/app.js`, `index.html`, `app.css`)

* **Structure** – title bar; sidebar (`CONFIGURATIONS`, profile list, `+ NEW`);
  workspace header (active profile name + device pill); three columns: ACTIONS,
  mouse stage with `TOP | LEFT` toggle, widgets (SENSITIVITY/CPI dial, POLLING RATE);
  bottom bar (`CONFIGS`, `LIVE PREVIEW ON/OFF`, status, `RECONNECT`, `REVERT`,
  `SAVE`); LED modal with colour picker, brightness, effect segment, Color Shift
  presets, custom stops; toast notifications.
* **Original artwork** – two inline SVGs (top and side views) drawn from scratch:
  white body gradient, centre strip, wheel, faceted Plumbob diamond and glow filters
  bound to the CSS custom property `--led`.  The B1–B5 and LED labels are SVG
  hotspot groups; clicking them highlights the matching ACTIONS row / opens the
  LED dialog.  No SteelSeries images, fonts or other vendor assets are used.
* **Optimistic sync** – UI edits mutate the local snapshot immediately, re-render,
  and schedule a debounced `POST /api/state` (70 ms).  A sequence counter discards
  stale responses; errors trigger a toast and a resync via `GET /api/state`.
* **Discrete actions** (`live preview`, `save`, `revert`, profile ops, `reconnect`)
  flush pending edits first, then call their endpoint and adopt the returned
  snapshot.  A monotonic `localRev` counter guards both debounced sync responses and
  action responses: if an optimistic edit happened while a request was in flight, the
  fresh device/profile fields are adopted but the local state is preserved and sent by
  the pending sync (regression test: Playwright UI smoke, run repeatedly).
* **Live LED preview** – an 80 ms timer computes the same gradient / brightness as
  the backend and writes `--led` on `<html>` (and the stage), so the mouse
  illustration, LED chip, dialog swatch and color picker reflect the effect in
  real time, including Color Shift animations.
* **Colour picker** – HSV state (`h,s,v`), draggable SV box and vertical hue bar
  (pointer events + capture), R/G/B number inputs, hex input accepting `RRGGBB` /
  `RGB` with or without `#`, Enter commits, 9-slot recent-colour strip persisted in
  `localStorage` (`sims4-panel-history`).  Picker is disabled while the effect is
  Color Shift or Off and re-enabled for Steady.
* **CPI dial** – SVG arc from 135° to 405° (270° sweep) with yellow→green gradient,
  four ticks, rotating needle and centre DPI readout; clicks are mapped by angle to
  the nearest of 400/800/1200/1600 (with snapping in the bottom gap), plus arrow
  buttons, scale buttons and ←/→/↑/↓ keys on the focusable dial.
* **Polling widget** – square-wave SVG (3/5/8 pulses for 125/250/500 Hz), styled
  range slider with orange fill, clickable tick labels and numeric badge.
* **Accessibility** – semantic buttons, `aria-label`s, `aria-valuenow` on the dial,
  visible focus rings, Escape closes the dialog, Backdrop click closes, Enter/Space
  activates SVG hotspots, focus is restored to the LED chip after closing.
* **Responsive rules** – below 1100 px the widgets drop beneath the stage; below
  820 px the sidebar hides and columns stack.  Tested without horizontal overflow at
  1280×800 and 1024×768.

### 4.5 Starting it: application menu and tray (v1.2.0)

* **Desktop entries** (installed by `install.sh` and the `.deb`):
  * `sims4-mouse-panel.desktop` — “Sims 4 Mouse Panel”; `Exec=<tray-launcher> --open`:
    starts the server + tray icon and opens the panel in the browser.  Launching it again
    reuses the running tray instance and just opens the browser.
  * `sims4-mouse-tray.desktop` — “Sims 4 Mouse Tray”; `Exec=<tray-launcher>`: starts the
    resident tray icon only (also the target written by the tray's Start on Login toggle).
* **Tray launcher** — `sims4-mouse-tray` (and `sims4-mouse-panel --tray`, `sims4-mousectl gui --tray`)
  runs the same loopback server in a daemon thread and then blocks in a GTK3 main loop with an
  Ayatana AppIndicator icon.  `--open` additionally opens the browser on startup.
* **Interpreter hand-over** — the tray needs PyGObject/GTK.  When the current interpreter cannot
  `import gi` (for example a bundled/dev Python), the launcher probes `/usr/bin/python3*` for a
  Python with `gi` and `os.execv`s into `launcher.main_tray` with the same arguments; if no such
  Python exists it falls back to the plain browser panel (`TrayUnavailable`).
* **Tray menu** (`Gtk.Menu` attached through DBusMenu):
  * `Open Control Panel` (also the secondary/middle-click target where supported);
  * a disabled status line refreshed every 3 s (`Connected · fw 1.50`, `Connected (dry-run)`,
    `Device offline`);
  * `Quick Lighting` submenu: Steady Red / Steady Sims Green / Steady Blue / Color Shift:
    Aurora, Ember, Ocean, Spectrum / LED Off.  Actions force live preview on and apply the
    merged state to the active profile (persisted to `panel.json`);
  * `Start on Login` check item — creates/removes
    `~/.config/autostart/sims4-mouse-tray.desktop` (`Exec` prefers `sims4-mouse-tray` on `PATH`,
    else the checkout launcher; `X-GNOME-Autostart-enabled=true`);
  * `Quit` — sets the indicator passive, shuts the HTTP server down, stops the effect thread and
    closes the device, removes the runtime file, quits GTK.  SIGINT/SIGTERM/SIGHUP take the same
    path.
* **Single instance** — while running, the tray writes
  `$XDG_RUNTIME_DIR/sims4-mousectl/sims4-mousectl-tray.json` (`{"pid", "url", "version"}`).
  `sims4-mouse-panel`, `sims4-mouse-tray` and `sims4-mousectl gui` check this file when using the
  default port/config (not `--dry-run`, not `--no-reuse`): if the PID is alive and the URL accepts
  TCP connections they reuse it (opening the browser when appropriate) and exit 0 instead of
  starting a second server.  Stale/dead entries are ignored.
* **Icon** — the indicator looks for `sims4-mouse-panel.svg` in the repo `packaging/` directory,
  the system hicolor theme or the user's hicolor theme and passes that directory via
  `set_icon_theme_path`; the icon file is the same original SVG installed by the desktop entries.

### 4.6 CLI integration

`sims4-mousectl gui [--port N] [--no-browser] [--tray] [--open]` forwards to
`panel.launcher.main` (plus the global `--dry-run` flag).  `bin/sims4-mouse-panel` and
the `sims4-mouse-panel` console script call `main`; `bin/sims4-mouse-tray` and the
`sims4-mouse-tray` console script call `main_tray` (tray default on).  The launcher prints the panel URL,
opens `webbrowser.open(url)` unless `--no-browser`, serves until Ctrl-C and shuts
down the controller (stopping the effect thread and closing the device).

### 4.7 Internationalisation (i18n, v1.3.0)

* **One source of strings per language** — `panel/static/locale-<code>.json` holds nested
  objects: UI sections (`titlebar`, `sidebar`, `device`, `actions`, `stage`, `cpi`, `polling`,
  `bar`, `status`, `effect`, `brightness`, `presets`, `led`, `toast`) plus a `tray` group for the
  tray menu/status.  Shipped codes: `en` (reference/fallback), `zh-CN`, `zh-TW`, `ja`.
  The same JSON files are consumed by the browser (via `/static/locale-*.json`) and by the tray
  (`tray.make_translator()`), so web and tray never drift apart.
* **Web UI** — static markup carries `data-i18n` (textContent), `data-i18n-html` (innerHTML for
  the two help paragraphs containing `<code>`/`<b>`), `data-i18n-title` (title attribute),
  `data-i18n-aria` (aria-label) and optional `data-i18n-vars` JSON for interpolated texts like
  `Button {n}`.  `applyStaticTranslations()` re-applies them on every language switch.
  Dynamic strings built in JS go through `t(key, vars)` with `{name}` placeholders;
  preset labels/summaries come from `presets.<name>.label|summary`, action success toasts are
  generated client-side (the server's English `message` is no longer displayed), and
  `buildStaticUI()` is re-run on a language switch so generated controls (segments, presets,
  custom stops, scale labels) pick up the new locale.
* **Selection order** — `?lang=` URL parameter → `localStorage["sims4-lang"]` →
  `navigator.languages` (`zh-TW/HK/MO/Hant` → `zh-TW`, other `zh` → `zh-CN`, `ja` → `ja`,
  `en` → `en`) → `en`.  A title-bar `<select id="langSelect">` (globe icon, native language names)
  calls `setLocale()`, persists the choice and rebuilds the UI.  `<html lang>` is updated.
* **Tray / launcher** — `tray.detect_locale()` reads `LANGUAGE`, `LC_ALL`, `LC_MESSAGES`,
  `LANG` (first matching entry, e.g. `zh_CN.UTF-8` → `zh-CN`); `make_translator(lang)` loads
  the locale JSON with English fallback and `{placeholder}` interpolation; `quick_action_label()`
  also translates preset names (`Color Shift: Aurora` → `色彩渐变：极光`).  `--lang CODE` on
  `sims4-mouse-panel` / `sims4-mouse-tray` / `sims4-mousectl gui` overrides detection and is
  appended as `?lang=CODE` to browser URLs opened by the launcher/tray.
* **Desktop / autostart entries** — templates carry `Name[zh_CN|zh_TW|ja]` and
  `Comment[zh_CN|zh_TW|ja]`; the autostart entry written by the tray likewise includes localized
  `Name`/`Comment` fields.
* **Quality gate** — `TrayHelperTests.test_locale_files_are_complete_and_consistent` flattens
  every locale and requires the exact same key set, non-empty string values and identical
  `{placeholder}` sets as English; `ui_smoke.py` switches the live UI through zh-CN / zh-TW / ja /
  en, checks translated static + dynamic strings and persistence across reload.
* **Adding a language** — copy `locale-en.json` → `locale-xx.json`, translate, add the code to
  `LOCALES` in `app.js` and `tray.py` (and to the `--lang` choices in `launcher.py` / `cli.py`).
  No other code changes are needed; the completeness test enforces parity.

## 5. Key design decisions

| Decision | Why |
| --- | --- |
| Local web UI served by Python instead of a native toolkit | identical look on every desktop, no Qt/GTK/Tk dependency, easy to style after the reference screenshot, testable headlessly with Playwright; the user already uses local web panels in other projects |
| Python stdlib only | no pip packages needed at runtime; works on fresh Ubuntu/Debian with `python3` ≥ 3.10 |
| Host-driven animations | the firmware only accepts steady colour frames; Engine 3 does the same at 10 fps, verified in the vendor descriptor's sequencer (`Sleep(100)`) |
| Software brightness | the vendor descriptor for 1038:1386 has no brightness command; scaling RGB reproduces the Engine UI's low/medium/high options |
| One-shot stop frame after steady colours | reproduces Engine's `write_all_illumination` (colour frame + all-zero frame); makes the LED reliable after a sequence was interrupted |
| Strict state validation & JSON profiles | malformed requests or edited files cannot silently put the mouse in an unknown state |
| Buttons/macros excluded | button remapping is implemented in Engine's Windows driver, not in the HID firmware; a Linux remapper is a separate project with real risk (losing mouse control); documented as an explicit non-goal |
| Deb + release automation | user-facing Linux deliverable: `sims4-mousectl_<ver>_all.deb` installs both commands, udev rule, desktop entry and docs; Git tags build and publish release assets automatically |
| JSON locale files shared by Web UI and tray | one translation per language, no gettext compilation or build step, testable for key/placeholder parity, easy for contributors to add languages |

## 6. Version history

* **1.0.0** (2026-12-26) – CLI + library, udev rule, installer, protocol documentation,
  60 unit tests; published to GitHub and Gitee.
* **1.0.1 / main fix** – CI smoke-test argument order and Python matrix (3.10–3.13).
* **1.4.0** (2026-12-27) – documentation localisation: README editions for 9 languages
  (简体中文, 繁體中文, English, 日本語, Français, Español, Português, Русский, العربية)
  with cross-language navigation in every file, link-integrity test (`tests/test_docs.py`,
  106 unit tests total), localized READMEs shipped in the .deb.
* **1.3.0** (2026-12-27) – internationalisation: English / 简体中文 / 繁體中文 / 日本語 for the
  web panel and tray menu, auto-detection, title-bar language switcher, `?lang=` URL parameter
  and `--lang` launcher option, localized desktop/autostart entries, shared locale JSON files,
  locale completeness tests (106 unit tests, 42-check UI smoke test).
* **1.2.0** (2026-12-27) – resident system-tray icon (`sims4-mouse-tray`, GTK3 + Ayatana
  AppIndicator) with quick lighting actions, status, Start on Login and Quit; two application
  menu entries; single-instance URL reuse; interpreter hand-over; tray helper tests (100 unit
  tests total); docs/release updates.
* **1.1.1** (2026-12-26) – patch: `install.sh` desktop entry now uses the full icon path
  (`.svg`) for broader desktop compatibility; release log and docs updates.
* **1.1.0** (2026-12-26) – graphical panel, CPI/polling commands and widgets,
  profile management, deb packaging, release workflow, 93 unit tests + 30-check UI
  smoke test, implementation/technical/testing/release docs, screenshots.

> AI生成
