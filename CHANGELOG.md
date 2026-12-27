# Changelog

All notable changes to this project are documented here.  The format loosely follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.4.0] - 2026-12-27

### Added

* **README translations in 9 languages** — 简体中文 (`README.md`), 繁體中文 (`README.zh-TW.md`),
  English (`README.en.md`), 日本語 (`README.ja.md`), Français (`README.fr.md`),
  Español (`README.es.md`), Português (`README.pt.md`), Русский (`README.ru.md`) and
  العربية (`README.ar.md`).
  * every README has a language navigation line linking to all other editions;
  * the two original READMEs gained the full 9-language bar and a note about README translations
    in their i18n section; the UI/tray i18n note now distinguishes UI languages (en / zh-CN /
    zh-TW / ja) from README languages (9);
  * all nine READMEs are included in the `.deb` documentation (`/usr/share/doc/sims4-mousectl/`).
* `tests/test_docs.py` (2 tests, total **106 unit tests**) validates that every README edition
  exists, is non-trivial, links to all other language files and has no broken local links.
* New section in `docs/TESTING.md` (§5.0) documenting the README translation check.

## [1.3.0] - 2026-12-27

### Added

* **Internationalisation (i18n)** for the panel and the tray:
  * Web panel languages: **English**, **简体中文**, **繁體中文**, **日本語** — automatic detection from the
    browser (`navigator.languages`), a globe language dropdown in the title bar that switches live and
    remembers the choice in `localStorage`, plus `?lang=CODE` URL and `--lang CODE` launch options
    (`sims4-mouse-panel`, `sims4-mouse-tray`, `sims4-mousectl gui`).
  * Tray menu / status / quick-lighting labels follow the system locale (`LANGUAGE`, `LC_ALL`,
    `LC_MESSAGES`, `LANG`; e.g. `zh_CN.UTF-8`, `zh_TW.UTF-8`, `ja_JP.UTF-8`) or `--lang`; preset names
    are translated too (e.g. `色彩渐变：极光`).
  * Desktop entries carry `Name[zh_CN|zh_TW|ja]` / `Comment[...]`; the autostart entry written by
    “Start on Login” likewise includes localized names.
  * Shared translation files `sims4_mousectl/panel/static/locale-{en,zh-CN,zh-TW,ja}.json` used by both
    the web UI and the tray; `t(key, vars)` lookup with `{name}` interpolation and English fallback;
    `data-i18n` markup plus dynamic string re-rendering on language change.
* 4 new unit tests (total **104**) including locale-file completeness (identical key sets and
  `{placeholder}` sets across languages); UI smoke test extended to 42 checks (language switching,
  dynamic translations, persistence across reload).
* Documentation: i18n sections in README (zh/en), `IMPLEMENTATION.md`, `TECHNICAL.md`;
  desktop-session i18n checks in `TESTING.md`; translation contributions guide in `CONTRIBUTING.md`.

### Fixed

* A non-default tray instance (`--dry-run`, custom `--config`, explicit `--port` or `--no-reuse`) no
  longer writes/clears the single-instance runtime URL file (`advertise` flag), so it cannot clobber a
  running default tray's URL.  (Restored the running instance's runtime entry after finding this.)

## [1.2.0] - 2026-12-27

### Added

* **Resident system-tray icon** — `sims4-mouse-tray` (also `sims4-mouse-panel --tray`,
  `sims4-mousectl gui --tray`) using GTK3 + Ayatana AppIndicator on the session's GTK Python
  (automatic interpreter hand-over from a Python without `gi`, browser-panel fallback when the
  bindings are missing).  Tray menu: **Open Control Panel**, live status line
  (`Connected · fw 1.50` / `Device offline`), **Quick Lighting** (Steady Red / Sims Green / Blue,
  Color Shift Aurora / Ember / Ocean / Spectrum, LED Off), **Start on Login** toggle writing
  `~/.config/autostart/sims4-mouse-tray.desktop`, and **Quit** (clean server/effect shutdown).
* **Application-menu entries** — “Sims 4 Mouse Panel” now starts `sims4-mouse-tray --open`
  (browser + tray icon) and a second entry “Sims 4 Mouse Tray” starts the tray only; both are
  installed by `install.sh` and the `.deb` (`.deb` Recommends `python3-gi` +
  `gir1.2-ayatanaappindicator3-0.1`).
* **Single-instance reuse** — a running tray writes a runtime URL file; launching
  `sims4-mouse-panel` / `sims4-mouse-tray` again reuses it (opens the browser) instead of starting
  a duplicate server.  `--no-reuse` forces a fresh instance.
* `sims4-mousectl gui` accepts `--tray` and `--open`; new launcher `bin/sims4-mouse-tray`,
  deb wrapper and console script.
* 7 new tray helper tests (total **100 unit tests**).
* Docs: tray/autostart/single-instance architecture in `IMPLEMENTATION.md` / `TECHNICAL.md`,
  desktop-session tray checks in `TESTING.md`, packaging/desktop entry updates in `RELEASE.md`,
  README sections “Starting it: application menu and tray icon”.

### Changed

* `install.sh` installs three launchers (`sims4-mousectl`, `sims4-mouse-panel`,
  `sims4-mouse-tray`), two desktop entries and the icon; desktop `Categories` trimmed to
  `Settings;HardwareSettings;` (passes `desktop-file-validate`).
* `sims4-mouse-panel.desktop` `Exec` uses the full tray launcher with `--open`.

## [1.1.1] - 2026-12-26

### Fixed

* `install.sh`: the source-install desktop entry now references the icon with its full
  `.svg` path, which is accepted by more desktop environments than an extension-less icon
  path.

### Changed

* Documentation refresh: `PROGRESS.md` records the published v1.1.0 results, the release
  log and the hardware verification evidence; `RELEASE.md`, `TESTING.md`,
  `IMPLEMENTATION.md`, READMEs and release notes use the 1.1.1 asset names.

## [1.1.0] - 2026-12-26

### Added

* **Graphical panel `sims4-mouse-panel` / `sims4-mousectl gui`** — a local web configuration
  panel on `127.0.0.1` modelled on SteelSeries Engine 3.2.6's “The Sims 4 Config” screen:
  * configurations sidebar with named profiles persisted to `~/.config/sims4-mousectl/panel.json`;
  * ACTIONS list and `B1–B5` / `LED` hotspots on an original two-view SVG mouse diagram
    (`TOP` / `LEFT`);
  * LED dialog with saturation/value + hue picker, R/G/B and hex inputs, 9 recent colours,
    Low/Medium/High brightness (software RGB scaling), effects `Steady`, `Color Shift`
    (Aurora, Ember, Ocean, Spectrum, Custom), and `Off`;
  * CPI dial (400/800/1200/1600, click/arrows/keys) and polling-rate waveform + slider
    (125/250/500 Hz);
  * `LIVE PREVIEW ON/OFF` staging, `REVERT`, `SAVE` to flash, device status and `RECONNECT`.
* Panel backend: strict state validation, diff-based HID apply, 10 Hz colour-shift worker thread,
  loopback HTTP JSON API with per-session token, Host check, CSP and path whitelist.
* CLI: `sims4-mousectl gui [--port N] [--no-browser]`; new launcher `bin/sims4-mouse-panel`.
* Protocol: CPI preset (`03 00 LL`) and polling rate (`04 00 LL`) frames and mappings.
* Packaging: `scripts/build-deb.sh`, `scripts/build-release.sh`, `packaging/` (control,
  postinst/postrm, copyright, launchers, desktop entry, icon), `.github/workflows/release.yml`
  publishing `.deb` + source tarball + `SHA256SUMS` on `v*` tags.
* Tests: `tests/test_panel.py` (31 cases) — total **93 unit tests**; `scripts/ui_smoke.py`
  (30-check Playwright headless UI test); `scripts/hw_verify.py` (11-check real-hardware
  `usbmon` verification).
* Documentation: `docs/IMPLEMENTATION.md`, `docs/TECHNICAL.md`, `docs/TESTING.md`,
  `docs/RELEASE.md`, `PROGRESS.md`, `RELEASE_NOTES.md`, screenshots in `docs/images/`;
  README/README.en rewritten for CLI + panel; `install.sh` also installs the panel launcher,
  desktop entry and icon.
* CI: Python matrix updated to 3.10–3.13; smoke step covers CLI and panel dry-runs.

### Fixed

* CI dry-run smoke step passed `--quiet` after the subcommand (argparse rejected it); argument
  order corrected.
* Panel: responses to in-flight discrete actions (live preview/save/profile switches) could
  overwrite a newer optimistic edit (e.g. a CPI click); `doAction()` now guards with a
  monotonic `localRev` counter so newer local edits are preserved and synced.  Found by
  repeated UI smoke runs, verified with 8 consecutive passing runs.

### Verified on hardware (1038:1386, firmware 1.50)

* Panel backend over HTTP + `usbmon`: Color Shift stream at 100.0 ms spacing (14 frames / 1.3 s),
  steady colour frame followed by the all-zero stop frame, SAVE frame `09 00`; mouse left steady
  red and saved.
* Polling 125 Hz measured at 124.4 Hz; CPI levels and 250/500 Hz remain descriptor-derived.

## [1.0.0] - 2026-12-26

### Added

* `sims4-mousectl` CLI and Python package (standard library only) talking to the SteelSeries
  “The Sims 4 Gaming Mouse” (1038:1386) over `/dev/hidraw*`.
* Lighting commands: `color`, `off`, `preset` (`aurora`, `ember`, `ocean`, `spectrum`), `shift`,
  `breathe`, `rainbow`, `save`, `info`, `list`.
* udev rule (`udev/60-sims4-mouse.rules`) and `install.sh` with `--uninstall`.
* `--dry-run`, `--device`, `--quiet`, `--repeat` and `--duration` options.
* Protocol documentation in `docs/protocol.md`, English and Chinese READMEs.
* Unit tests (unittest, no hardware required) and a GitHub Actions CI workflow.

### Verified

* On a real 1038:1386 mouse with firmware 1.50: steady colour, off, firmware query, `--save`
  persistence across a replug, and a visual check of all lighting effects (`rainbow`, `breathe`,
  `preset spectrum`, `preset aurora`, `shift`) — every effect looked as expected.
* Frame format and timing derived from the SteelSeries Engine 3 device descriptors (3.3.3, 3.4.0,
  3.12.0): color-shift frames are `07 00 RR GG BB` streamed every 100 ms, closed by the all-zero
  frame; confirmed on the wire with usbmon.

> AI生成
