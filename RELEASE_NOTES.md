# sims4-mousectl v1.4.0

Linux control for the SteelSeries **“The Sims 4 Gaming Mouse”** (USB `1038:1386`):
CLI + graphical configuration panel + resident tray icon + multi-language UI — now with
**README documentation in nine languages**.

## New in 1.4.0 — README in 9 languages

* **简体中文** — [README.md](README.md)
* **繁體中文** — [README.zh-TW.md](README.zh-TW.md)
* **English** — [README.en.md](README.en.md)
* **日本語** — [README.ja.md](README.ja.md)
* **Français** — [README.fr.md](README.fr.md)
* **Español** — [README.es.md](README.es.md)
* **Português** — [README.pt.md](README.pt.md)
* **Русский** — [README.ru.md](README.ru.md)
* **العربية** — [README.ar.md](README.ar.md)

Every README starts with a navigation line linking to all the other language editions; the two
original READMEs were updated with the same 9-language bar.  All nine files follow the same
structure (intro, screenshot, features, installation via `.deb` / source, app-menu & tray
start-up, CLI examples, docs links, hardware verification summary, limitations, license).

* **Tests** — `tests/test_docs.py` (2 tests, **106 unit tests total**) checks that every README
  edition exists, is non-trivial, links to every other language file and has no broken local
  relative links.
* **Packaging** — the `.deb` now ships all nine README files in
  `/usr/share/doc/sims4-mousectl/`.
* **Docs** — `docs/TESTING.md` §5.0 documents the README check; `CONTRIBUTING.md` explains how to
  add or improve a README translation; `IMPLEMENTATION.md` / `TECHNICAL.md` mention the 9
  documentation editions.

### Note on UI languages vs README languages

The interactive UI / tray translations remain **English, 简体中文, 繁體中文, 日本語**
(`locale-{en,zh-CN,zh-TW,ja}.json`; auto-detection, language dropdown, `?lang=`, `--lang`;
see v1.3.0 below).  The 9-language list applies to the README documentation.

## Also included (since 1.0.0)

* **Graphical panel `sims4-mouse-panel`** modelled on SteelSeries Engine 3.2.6's
  “The Sims 4 Config”: profiles sidebar, ACTIONS + two-view SVG mouse with `B1–B5`/`LED`
  hotspots, LED dialog (SV + hue picker, RGB/hex, recent colours, Low/Medium/High brightness,
  Steady / Color Shift with 5 presets incl. Custom / Off), CPI dial 400–1600, polling-rate
  waveform + slider 125/250/500 Hz, LIVE PREVIEW / REVERT / SAVE to flash.
* **Tray icon `sims4-mouse-tray`** (GTK3 + Ayatana AppIndicator, automatic GTK-Python hand-over,
  browser fallback): Open Control Panel, live status, Quick Lighting, Start on Login, Quit;
  single-instance URL reuse; two application-menu entries (“Sims 4 Mouse Panel” opens browser +
  tray, “Sims 4 Mouse Tray” tray only).
* **i18n (v1.3.0)**: web panel + tray languages English / 简体中文 / 繁體中文 / 日本語, automatic
  detection, title-bar language switcher persisted in `localStorage`, `?lang=CODE` and
  `--lang CODE`, localized desktop and autostart entries, shared locale JSON files with a
  key/placeholder parity test.
* **CLI `sims4-mousectl`**: `color`, `off`, `preset`, `shift`, `breathe`, `rainbow`, `save`,
  `info`, `list`, `gui`; udev rule + `install.sh`.
* **Verified on hardware (firmware 1.50):** steady colours, 27 s visual effect demo confirmed by
  the owner, `--save` survives a replug; panel backend on the wire: Color Shift at 100.0 ms
  (14 frames / 1.3 s), steady frame + all-zero stop frame, SAVE `09 00`; polling 125 Hz measured
  124.4 Hz.  CPI levels and 250/500 Hz remain descriptor-derived (see `docs/TESTING.md`).

## Assets

| File | Notes |
| --- | --- |
| `sims4-mousectl_1.4.0_all.deb` | Debian/Ubuntu package (`python3 >= 3.10`, tray Recommends `python3-gi` + `gir1.2-ayatanaappindicator3-0.1`); installs CLI, panel, tray, 4 UI locales, 9 READMEs, udev rule, two localized menu entries, icon, docs |
| `sims4-mousectl-1.4.0.tar.gz` | source archive of the tag |
| `SHA256SUMS` | sha256 of both assets |

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
# app menu → “Sims 4 Mouse Panel” (opens panel + tray), or:
sims4-mouse-panel --lang zh-CN
sims4-mouse-tray
sims4-mousectl info
```

## Known limitations

* Button remapping and macros are not implemented (ACTIONS list / B1–B5 hotspots are layout
  parity only — use Linux input-layer tools if needed).
* Animations are streamed by the host at 10 fps and stop when the panel/tray/CLI exits (LED keeps
  the last colour).  Brightness is software RGB scaling.
* Tray needs a StatusNotifierWatcher (GNOME AppIndicator extension / KDE); without it the tray is
  invisible — the browser panel still works (automatic fallback when the GTK libraries are missing).
* Technical error messages from the local HTTP API and the long-form technical docs
  (`docs/IMPLEMENTATION.md`, `TECHNICAL.md`, `TESTING.md`, `RELEASE.md`, `protocol.md`) are in
  English; README editions are available in 9 languages.
* A tray process started before upgrading keeps its old menu language until restarted; the web
  panel it serves already uses the new locale files on refresh.
* Single target device: `1038:1386` only.

> AI生成
