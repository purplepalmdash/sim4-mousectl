# sims4-mousectl v1.2.0

Linux control for the SteelSeries **“The Sims 4 Gaming Mouse”** (USB `1038:1386`):
CLI + graphical configuration panel + **resident system-tray icon**, shipped with a `.deb` package.

## New in 1.2.0

* **Tray icon (`sims4-mouse-tray`)** — runs the panel server and shows a system-tray icon
  (GTK3 + Ayatana AppIndicator, using the session's GTK Python; a Python without PyGObject
  automatically hands over to `/usr/bin/python3`).  Menu:
  * **Open Control Panel** (opens the browser; also the middle-click target);
  * status line — `Connected · fw 1.50` / `Connected (dry-run)` / `Device offline`, refreshed every 3 s;
  * **Quick Lighting** — Steady Red, Steady Sims Green, Steady Blue; Color Shift: Aurora, Ember,
    Ocean, Spectrum; LED Off;
  * **Start on Login** — toggles `~/.config/autostart/sims4-mouse-tray.desktop`;
  * **Quit** — stops the server + effect stream and exits cleanly.
* **Application menu** — after install you get two entries (search “Sims 4”):
  * **Sims 4 Mouse Panel** (`模拟人生4 鼠标控制面板`) → `sims4-mouse-tray --open`:
    opens the panel in the browser and keeps a tray icon; launching again focuses the existing
    instance (single-instance URL file, no duplicate servers);
  * **Sims 4 Mouse Tray** (`模拟人生4 鼠标托盘`) → tray icon only.
* `sims4-mouse-panel --tray [--open]`, `sims4-mousectl gui --tray [--open]`, `--no-reuse`.
* `.deb` now Recommends `python3-gi` and `gir1.2-ayatanaappindicator3-0.1`, installs
  `/usr/bin/sims4-mouse-tray` and both `.desktop` entries.
* 7 new tray helper tests (100 unit tests total); docs updated (tray architecture, autostart,
  single-instance, desktop-session verification).

## Also included (since 1.0.0)

* **Graphical panel `sims4-mouse-panel`** modelled on SteelSeries Engine 3.2.6's
  “The Sims 4 Config”: configurations sidebar, ACTIONS + mouse diagram with `TOP`/`LEFT` views and
  `B1–B5`/`LED` hotspots, LED dialog (saturation/value + hue picker, RGB/hex, 9 recent colours,
  brightness Low/Medium/High software scaling, Steady / Color Shift with 5 presets incl. Custom /
  Off), CPI dial 400–1600, polling-rate waveform + slider 125/250/500 Hz, profiles, LIVE PREVIEW,
  REVERT, SAVE to flash.
* **CLI `sims4-mousectl`**: `color`, `off`, `preset`, `shift`, `breathe`, `rainbow`, `save`, `info`,
  `list`, `gui`; udev rule + `install.sh`.
* **Verified on hardware (firmware 1.50)**: steady colours, 27 s visual effect demo confirmed by
  the owner, `--save` survives a replug; panel backend on the wire: Color Shift at 100.0 ms
  (14 frames / 1.3 s), steady frame + all-zero stop frame, SAVE `09 00`; polling 125 Hz measured
  124.4 Hz.  CPI levels and 250/500 Hz remain descriptor-derived (see `docs/TESTING.md`).
* **Fixed**: panel action responses no longer overwrite newer optimistic edits (`localRev`
  guard, caught by repeated UI smoke runs); `install.sh` desktop icon path uses the full `.svg`.

## Assets

| File | Notes |
| --- | --- |
| `sims4-mousectl_1.2.0_all.deb` | Debian/Ubuntu package (`python3 >= 3.10`, tray Recommends `python3-gi` + `gir1.2-ayatanaappindicator3-0.1`); installs CLI, panel, tray, udev rule, two menu entries, icon, docs |
| `sims4-mousectl-1.2.0.tar.gz` | source archive of the tag |
| `SHA256SUMS` | sha256 of both assets |

```sh
sudo apt install ./sims4-mousectl_1.2.0_all.deb
# then search “Sims 4” in the app menu → “Sims 4 Mouse Panel”, or run:
sims4-mouse-tray          # resident tray icon
sims4-mouse-panel         # panel in the browser (+ tray when started via the menu entry)
sims4-mousectl info
```

## Known limitations

* Button remapping and macros are not implemented (Windows driver-level feature; the ACTIONS list
  and B1–B5 hotspots are visual parity only — use Linux input-layer tools if needed).
* Animations are streamed by the host at 10 fps and stop when the panel/tray/CLI exits (LED keeps
  the last colour).  Brightness is software RGB scaling.
* Tray needs a StatusNotifierWatcher (GNOME AppIndicator extension / KDE); without it the tray is
  invisible — the browser panel still works (the launcher falls back automatically when the GTK
  libraries themselves are missing).
* Single target device: `1038:1386` only.

> AI生成
