# sims4-mousectl v1.3.0

Linux control for the SteelSeries **“The Sims 4 Gaming Mouse”** (USB `1038:1386`):
CLI + graphical configuration panel + resident tray icon, now with **multi-language UI**.

## New in 1.3.0 — i18n / 多语种

* **Languages:** English, **简体中文**, **繁體中文**, **日本語** — complete translations for the
  web panel and the tray menu (shared `locale-<code>.json` files).
* **Web panel**
  * automatic language detection from the browser (`navigator.languages`);
  * globe **language dropdown** in the title bar — switches live, remembers the choice in
    `localStorage` (survives reloads);
  * URL override `?lang=zh-CN` and launch override `--lang CODE` on `sims4-mouse-panel`,
    `sims4-mouse-tray` and `sims4-mousectl gui`;
  * all dynamic strings translated too: device status, toasts, effect hints, preset names &
    summaries (e.g. 极光 / 余烬 / 海洋 / 光谱), color history / custom-stop labels, dialog hints.
* **Tray & desktop**
  * tray menu, status line and Quick Lighting labels follow the system locale
    (`LANG`/`LC_ALL`/`LANGUAGE`, e.g. `zh_CN.UTF-8`, `zh_TW.UTF-8`, `ja_JP.UTF-8`) or `--lang`;
    preset actions become e.g. `色彩渐变：极光`;
  * desktop entries and the “Start on Login” autostart file carry localized `Name` / `Comment`
    fields (`zh_CN`, `zh_TW`, `ja`).
* **Tests & docs:** locale completeness test (identical key sets and `{name}`/`{fw}` placeholders
  across en / zh-CN / zh-TW / ja), translator tests, 42-check Playwright UI smoke test (language
  switching, dynamic strings, reload persistence), desktop-session checks; README i18n section
  and “Adding a language” guide in `CONTRIBUTING.md`.

### Fixed

* Non-default tray instances (`--dry-run`, custom `--config`, explicit `--port`, `--no-reuse`) no
  longer write or clear the single-instance runtime URL file, so they cannot clobber a running
  tray's URL (`advertise` flag).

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
* **CLI `sims4-mousectl`**: `color`, `off`, `preset`, `shift`, `breathe`, `rainbow`, `save`,
  `info`, `list`, `gui`; udev rule + `install.sh`.
* **Verified on hardware (firmware 1.50):** steady colours, 27 s visual effect demo confirmed by
  the owner, `--save` survives a replug; panel backend on the wire: Color Shift at 100.0 ms
  (14 frames / 1.3 s), steady frame + all-zero stop frame, SAVE `09 00`; polling 125 Hz measured
  124.4 Hz.  CPI levels and 250/500 Hz remain descriptor-derived (see `docs/TESTING.md`).
* **Fixed earlier:** optimistic-edit vs action-response race in the panel (`localRev` guard);
  `install.sh` desktop icon uses the full `.svg` path.

## Assets

| File | Notes |
| --- | --- |
| `sims4-mousectl_1.3.0_all.deb` | Debian/Ubuntu package (`python3 >= 3.10`, tray Recommends `python3-gi` + `gir1.2-ayatanaappindicator3-0.1`); installs CLI, panel, tray, 4 locales, udev rule, two localized menu entries, icon, docs |
| `sims4-mousectl-1.3.0.tar.gz` | source archive of the tag |
| `SHA256SUMS` | sha256 of both assets |

```sh
sudo apt install ./sims4-mousectl_1.3.0_all.deb
# app menu → “Sims 4 Mouse Panel” (opens panel + tray), or:
sims4-mouse-panel --lang zh-CN     # force a language
sims4-mouse-tray                   # tray follows your system LANG
sims4-mousectl info
```

## Known limitations

* Button remapping and macros are not implemented (ACTIONS list / B1–B5 hotspots are layout
  parity only — use Linux input-layer tools if needed).
* Animations are streamed by the host at 10 fps and stop when the panel/tray/CLI exits (LED keeps
  the last colour).  Brightness is software RGB scaling.
* Tray needs a StatusNotifierWatcher (GNOME AppIndicator extension / KDE); without it the tray is
  invisible — the browser panel still works (automatic fallback when the GTK libraries are missing).
* Technical error messages originating from the local HTTP API are English (the main UI, status
  lines, toasts and help texts are translated).
* A tray process started before upgrading keeps its old menu language until restarted; the web
  panel it serves already uses the new locale files on refresh.
* Single target device: `1038:1386` only.

> AI生成
