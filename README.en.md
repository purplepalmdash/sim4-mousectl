# sims4-mousectl

Linux control for the **SteelSeries “The Sims 4 Gaming Mouse”** (USB `1038:1386`): RGB lighting,
CPI and polling rate — through the dependency-free CLI `sims4-mousectl` and the graphical panel
`sims4-mouse-panel`, modelled on the SteelSeries Engine 3.2.6 “The Sims 4 Config” screen.
No Wine, no vendor software, no third-party Python packages.

[![CI](https://github.com/purplepalmdash/sim4-mousectl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/purplepalmdash/sim4-mousectl/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/purplepalmdash/sim4-mousectl)](https://github.com/purplepalmdash/sim4-mousectl/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Languages:** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## Graphical panel: Sims 4 Mouse Panel

`sims4-mouse-panel` (or `sims4-mousectl gui`) serves a local web panel on `127.0.0.1` and opens it in
your browser.  It works offline (no external fonts/scripts) and follows the layout of the
[SteelSeries Engine 3.2.6 Sims 4 mouse configuration page](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html):

* Left **CONFIGURATIONS** sidebar with profiles (`+ NEW` creates, click switches, ✕ deletes),
  stored in `~/.config/sims4-mousectl/panel.json`;
* **ACTIONS** list plus **B1–B5 / LED** hotspots on the mouse diagram, with `TOP | LEFT` views
  (original SVG artwork, no vendor images);
* Click the LED chip or the glowing wheel/Plumbob to open the **Lighting dialog**:
  * saturation/value square + hue bar, R/G/B fields, hex field (`RRGGBB` / `RGB`), 9 recent colours;
  * **Brightness**: Low / Medium / High (the firmware has no brightness command; the panel scales
    RGB in software by 35 % / 65 % / 100 %);
  * **Effect**: **Steady**, **Color Shift** (5 presets: Aurora, Ember, Ocean and Spectrum recreate
    the gradients Engine 3 shipped for this mouse; Custom edits 2–6 colour stops, 3 in the UI) and
    **Off**;
* Right **SENSITIVITY 1 (CPI)** dial: 400 / 800 / 1200 / 1600 — click the ring, the arrows, or use
  the keyboard arrows;
* **POLLING RATE** square-wave graph + 3-stop slider: 125 / 250 / 500 Hz;
* Bottom bar: **CONFIGS** (collapse sidebar), **LIVE PREVIEW ON/OFF**, **RECONNECT**, **REVERT**,
  **SAVE**:
  * with Live Preview on, edits reach the mouse immediately; switch it off to stage changes until
    SAVE;
  * **SAVE** applies the current state and writes the current colour to the mouse flash (`09 00`);
  * **REVERT** returns to the last SAVEd snapshot;
  * a disconnected mouse shows `Device offline` with RECONNECT.

More screenshots: `docs/images/panel-led-dialog.png`, `docs/images/panel-colorshift.png`.

Notes:

* Color Shift and the CLI animations are **streamed by the host at 10 fps** (the same approach as
  Engine 3 on Windows). When the panel process exits the LED keeps the last colour shown; nothing
  keeps animating inside the mouse;
* the colour picker is disabled while Color Shift or Off is selected;
* button remapping and macros are a Windows-driver feature and are **not implemented** here (on
  Linux use input-layer tools such as `input-remapper`); the ACTIONS list and B1–B5 hotspots are
  layout parity only;
* the panel listens on `127.0.0.1` only, uses a random per-run token (`X-Sims4-Token`), validates
  the Host header and sends a CSP — other web pages cannot drive your mouse through localhost.

```sh
sims4-mouse-panel                 # open the panel (default browser; Ctrl-C stops it)
sims4-mousectl gui                # same entry point
sims4-mouse-panel --no-browser --port 8765 --dry-run   # no hardware, fixed port
```

## Starting it: application menu and tray icon

After installing (`.deb` or `install.sh`) two entries appear in the application menu (search for “Sims 4”, or
right-click to pin to the dock/taskbar):

* **Sims 4 Mouse Panel**: opens the panel in the browser and keeps a **resident system-tray icon**; launching
  it again just re-opens the existing panel instead of starting a second server.
* **Sims 4 Mouse Tray**: starts the tray icon only (no browser window).

Tray menu (GNOME top bar / KDE tray, via the AppIndicator extension that Ubuntu ships):

* **Open Control Panel** — open the panel in the browser;
* status line — `Connected · fw 1.50` or `Device offline` (refreshed every 3 s);
* **Quick Lighting** — one-click Steady Red / Steady Sims Green / Steady Blue / Color Shift: Aurora·Ember·Ocean·Spectrum / LED Off;
* **Start on Login** — toggles `~/.config/autostart/sims4-mouse-tray.desktop` so the tray icon comes back at login;
* **Quit** — stops the panel server and streaming, and exits (the LED stays on the last colour).

The tray uses PyGObject + Ayatana AppIndicator (present on Ubuntu GNOME; the `.deb` declares
`Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1`). If those libraries are missing,
`sims4-mouse-tray` falls back to the browser-panel mode and lighting control still works. Running
`./bin/sims4-mouse-tray` from a checkout automatically hands over to the system `/usr/bin/python3` that ships GTK.

## Interface languages and i18n

The panel, tray menu and desktop entries ship with these languages:

| Language | Code | Web panel | Tray menu | Desktop Name/Comment |
| --- | --- | --- | --- | --- |
| English | `en` | ✅ | ✅ | ✅ (fallback language) |
| 简体中文 | `zh-CN` | ✅ | ✅ | ✅ (`zh_CN`) |
| 繁體中文 | `zh-TW` | ✅ | ✅ | ✅ (`zh_TW`) |
| 日本語 | `ja` | ✅ | ✅ | ✅ |

* **Automatic detection** — the web panel follows the browser languages (`navigator.languages`); the tray /
  autostart entry follows the system `LANG` / `LC_ALL` / `LANGUAGE` (e.g. `zh_CN.UTF-8` → Simplified Chinese,
  `zh_TW.UTF-8` → Traditional Chinese, `ja_JP.UTF-8` → Japanese); desktop entries carry localized
  `Name` / `Comment` fields rendered by the desktop environment.
* **Manual switching** — the globe dropdown in the panel title bar switches language live and remembers the
  choice in browser `localStorage`; a URL parameter (`?lang=zh-CN`) or launch option (`--lang zh-CN` for
  `sims4-mouse-panel`, `sims4-mouse-tray` and `sims4-mousectl gui`) also forces a language.  The tray menu
  uses the language chosen at tray start-up.
* **Translation files** — all panel and tray strings live in `sims4_mousectl/panel/static/locale-<code>.json`
  (the same files feed both the web UI and the tray).  The web UI uses `data-i18n` attributes plus `t(key, vars)`
  with English fallback; a unit test asserts that every language has the same key set and the same
  `{name}` / `{fw}` placeholders as English, so missing or misaligned translations fail the suite.
* **README translations** — documentation is available in 9 languages: 简体中文, 繁體中文, English, 日本語, Français, Español, Português, Русский, العربية; every README links to the other eight at the top (`tests/test_docs.py` checks the cross-language nav links and all local relative links).
* **Adding a language** — copy `locale-en.json` to `locale-xx.json`, translate it, add the code to `LOCALES`
  in `app.js` and `tray.py` and to the `--lang` choices in `launcher.py` / `cli.py`, then run
  `python3 -m unittest discover -s tests`.  Translation PRs are welcome.

## CLI quick reference

| Lighting effect | Command |
| --- | --- |
| Steady colour (any 24-bit RGB) | `sims4-mousectl color '#19ff00'` |
| LED off | `sims4-mousectl off` |
| Windows-style Color Shift presets: `aurora`, `ember`, `ocean`, `spectrum` | `sims4-mousectl preset aurora` |
| Custom multi-colour cycle | `sims4-mousectl shift red,orange,yellow` |
| Breathing | `sims4-mousectl breathe cyan --period 2.5` |
| Rainbow cycle | `sims4-mousectl rainbow --period 8` |
| Save current colour to mouse flash | add `--save`, or `sims4-mousectl save` |
| Device + firmware version | `sims4-mousectl info` |
| Open the graphical panel | `sims4-mousectl gui` / `sims4-mouse-panel` |

The firmware only understands “set a steady colour”, so every animation is host-driven: colour
frames are streamed at 10 fps exactly like SteelSeries Engine's color shift. Effects run in the
foreground until Ctrl-C (or `--repeat` / `--duration`); the LED keeps the last colour shown.

## Supported hardware

* SteelSeries “The Sims 4 Gaming Mouse” — USB ID `1038:1386` (tested firmware `1.50`)
* Interface 0: vendor HID, usage page `0xFFC0`

Other SteelSeries mice use different protocols (see [rivalcfg](https://github.com/flozz/rivalcfg));
this tool targets `1038:1386` only and never changes button mappings.

## Install

Requirements: Linux with `hidraw` (any current distro) and Python ≥ 3.10 (standard library only).

### Option 1: `.deb` package (release asset)

Download `sims4-mousectl_1.4.0_all.deb` from
[GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases), then:

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
sims4-mouse-panel        # or: sims4-mousectl gui; the app menu also has “Sims 4 Mouse Panel”
sims4-mousectl info
```

The package installs `/usr/bin/sims4-mousectl`, `/usr/bin/sims4-mouse-panel`, `/usr/bin/sims4-mouse-tray`, the Python package
under `/usr/lib/sims4-mousectl`, the udev rule `/usr/lib/udev/rules.d/60-sims4-mouse.rules`, two desktop
entries (“Sims 4 Mouse Panel” / “Sims 4 Mouse Tray”) and the icon, and documentation.  Maintainer
scripts refresh udev and the desktop database. Remove with `sudo apt remove sims4-mousectl`.

### Option 2: source install (`install.sh`)

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # udev rule + both launchers + desktop entry/icon
sims4-mousectl info
```

`install.sh` installs `udev/60-sims4-mouse.rules` into `/etc/udev/rules.d/` and reloads udev,
symlinks `bin/sims4-mousectl`, `bin/sims4-mouse-panel` and `bin/sims4-mouse-tray` into
`/usr/local/bin` (or `~/.local/bin` when `/usr/local` is not writable), and installs both desktop
entries and the icon under `$PREFIX/share`.
Replug the mouse once if it was connected; uninstall with `sudo ./install.sh --uninstall`.

**No install wanted?** Run straight from the checkout (with the udev rule or sudo):

```sh
./bin/sims4-mousectl --help
./bin/sims4-mouse-panel --help
sudo ./bin/sims4-mousectl color red
```

Manual alternative: copy `udev/60-sims4-mouse.rules` to `/etc/udev/rules.d/`, run
`sudo udevadm control --reload-rules && sudo udevadm trigger --subsystem-match=hidraw`, and symlink
`bin/sims4-mousectl` / `bin/sims4-mouse-panel` into a directory on `PATH`.

You need write access to the mouse's vendor hidraw node. If the tool reports `permission denied`,
the udev rule is not active yet (replug / `install.sh`) or run it with `sudo`.

## CLI usage

```text
sims4-mousectl [--device PATH] [--dry-run] [--quiet] COMMAND ...

info                           device path + firmware version
color COLOR [--save]           steady LED colour
off [--save]                   LED off
preset NAME [--period S]       aurora | ember | ocean | spectrum (22 s per loop default)
shift COLOR... [--period S]    cycle two or more colours (4 s per loop default)
breathe COLOR [--period S]     fade in/out (2.4 s/cycle default)
rainbow [--period S]           hue cycle (8 s/cycle default)
save                           store current lighting settings in mouse flash
list                           show presets, named colours and effects
gui [--port N] [--no-browser] [--tray] [--open] [--lang CODE]
                               open the graphical panel (--tray keeps a tray icon, --open opens the browser,
                               --lang selects the interface language)
```

Dedicated launchers: `sims4-mouse-panel` (panel + browser) and `sims4-mouse-tray` (resident tray icon;
same as `sims4-mouse-panel --tray`).

Colours: `#RRGGBB`, `RRGGBB`, `#RGB`, `rgb(r,g,b)` or names from `sims4-mousectl list`
(`red`, `green`, `blue`, `white`, `orange`, `cyan`, `magenta`, `sims`, `warm-white`, …).

All effects accept `--repeat N` (default 0 = run until Ctrl-C), `--duration SECONDS` (the shorter
limit wins), `--dry-run` (print the 33-byte HID frames instead of sending; without a device an
infinite effect simulates one loop and exits), `-d PATH` and `-q`.

```sh
sims4-mousectl color '#19ff00'           # The Sims plumbob green, steady
sims4-mousectl color red --save          # also survives unplug / reboot
sims4-mousectl preset spectrum           # Windows-style rainbow pulse, Ctrl-C to stop
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

`--dry-run color red` prints the frames that would be sent:

```console
$ sims4-mousectl --dry-run color red
dry-run: 00 07 00 FF 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
dry-run: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
LED set to #ff0000
```

## How it works

* Interface 0 is a vendor HID interface. Commands are 32-byte HID output reports; on Linux a
  leading report ID (`0x00`) is prepended, so the buffer written to hidraw is 33 bytes.
* `07 00 RR GG BB` sets the LED colour; an all-zero 33-byte frame ends streamed colours and commits
  a steady colour; `09 00` saves to flash; `10 00` queries the firmware (`50 01` → `1.50`);
  `03 00 LL` selects CPI; `04 00 LL` selects polling rate (mapped from the vendor descriptor /
  Engine UI).
* SteelSeries Engine streams color-shift frames every 100 ms; the built-in presets recreate the
  gradients Engine 3 shipped for this mouse (`aurora`, `ember`, `ocean`, `spectrum`).
* Panel backend: `panel.state` (validation) → `panel.controller` (state machine, HID I/O, 10 Hz
  effect thread, profiles) → `panel.server` (loopback HTTP with token/Host/CSP); the frontend is
  plain HTML/CSS/JS with original inline SVG artwork.

Protocol details and reverse-engineering notes: [docs/protocol.md](docs/protocol.md). Architecture
and internals: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) and
[docs/TECHNICAL.md](docs/TECHNICAL.md).

## Verification and tests

* **106 unit tests** (no hardware, no browser): protocol frames, colour maths, effect timing,
  device discovery, CLI, panel state machine/HTTP/security, launcher/config paths, tray helpers
  (autostart file, runtime URL file, tray arguments) and i18n checks (locale normalization/env
  detection, translator fallback, identical key sets + placeholders in en / zh-CN / zh-TW / ja);
  CI runs on Python 3.10–3.13.
* **42-check headless UI smoke test** (`scripts/ui_smoke.py`, Playwright Chromium): picker/hex/
  custom stops/preset switching, Off frames, CPI dial & arrow keys, polling slider, live preview
  staging/re-apply, SAVE/REVERT, profile new/switch/delete, view toggle, language switching
  (zh-CN / zh-TW / ja → en, persisted across reload) and no console errors.
* **11-check real-hardware wire test** (`scripts/hw_verify.py`, usbmon): 14-frame Color Shift stream
  at 100.0 ms spacing with `07 00` frames, steady frame + all-zero stop frame, SAVE frame `09 00`,
  firmware 1.50.
* Owner-confirmed visual checks: steady colours and a 27 s demo (rainbow → breathe → spectrum →
  aurora → shift → red); `--save` green survived a replug (red was saved back afterwards).
* Polling 125 Hz measured at 124.4 Hz; the 250/500 Hz settings and CPI levels follow the vendor
  descriptor / Engine UI mapping — independent measurements are future work (see
  [docs/TESTING.md](docs/TESTING.md)).

## Notes and limitations

* One RGB LED zone; animations are limited to the 10 Hz host stream (Engine uses the same rate)
  and only run while the panel/CLI process is alive.
* No hardware brightness: the panel's Brightness and the CLI's `--min-brightness` /
  `--max-brightness` scale RGB in software.
* Colours set without `--save` are volatile; use `--save` or `sims4-mousectl save` to persist to
  flash. The mouse has no lighting readback, so the panel tracks the SAVEd snapshot locally.
* Button remapping/macros are not implemented; the mouse's button mapping is never modified.
* CPI/polling commands are descriptor-derived; feedback from other 1038:1386 owners is welcome.

## Development and building

```sh
python3 -m unittest discover -s tests -v      # 106 unit tests, no hardware
python3 scripts/ui_smoke.py                   # 42 UI checks (optional playwright + chromium)
sudo python3 scripts/hw_verify.py             # 11 wire checks with the mouse + usbmon
scripts/build-deb.sh                          # dist/sims4-mousectl_<ver>_all.deb
scripts/build-release.sh                      # .deb + source tarball + SHA256SUMS (clean tree required)
```

Documentation index:

* [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) — implementation notes (reference mapping, modules, UI structure, decisions)
* [docs/TECHNICAL.md](docs/TECHNICAL.md) — technical reference (protocol, frames, threading, HTTP security, packaging)
* [docs/TESTING.md](docs/TESTING.md) — test documentation (unit/UI/hardware results and how to reproduce)
* [docs/RELEASE.md](docs/RELEASE.md) — release and packaging guide (deb layout, release workflow, dual remotes)
* [docs/protocol.md](docs/protocol.md) — protocol reverse-engineering notes and evidence
* [PROGRESS.md](PROGRESS.md) — progress log (milestones, evidence, backlog)
* [CHANGELOG.md](CHANGELOG.md) / [CONTRIBUTING.md](CONTRIBUTING.md)

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `permission denied opening /dev/hidrawN` | install the udev rule (`sudo ./install.sh` or the .deb), replug the mouse, or run with `sudo` |
| `no hidraw node found for 1038:1386` | check `lsusb`; the mouse is not plugged in, or hidraw is unavailable |
| Panel does not open / no browser window | open the `panel: http://127.0.0.1:<port>/` URL printed in the terminal; `--no-browser` never opens one; pick a free port (`--port 0` is automatic) |
| Panel says `Device offline` | plug the mouse in and press `RECONNECT`; check `sims4-mousectl info` and permissions |
| LED does not change | make sure nothing else (a Windows VM, another panel instance) is driving the mouse; try `sims4-mousectl color red` then `info` |
| Animation stutters | use a longer `--period`; `breathe`/`rainbow` `--interval` can go down to 0.011 s |
| Wrong `/dev/hidrawN` chosen | pass `-d /dev/hidrawN` to the CLI; the panel auto-detects the vendor interface (usage page `0xFFC0`) |

## Disclaimer

Unofficial community project, not affiliated with or endorsed by SteelSeries or EA. “SteelSeries”
and “The Sims 4” are trademarks of their respective owners. No vendor binaries, firmware or UI
assets are included; the mouse illustration and icon are original SVG drawings.

## License

[MIT](LICENSE)

> AI生成
