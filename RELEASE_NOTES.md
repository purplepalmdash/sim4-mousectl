# sims4-mousectl v1.1.1

Linux control for the SteelSeries **“The Sims 4 Gaming Mouse”** (USB `1038:1386`) —
now with a dedicated **graphical configuration panel** modelled on the SteelSeries
Engine 3.2.6 “The Sims 4 Config” screen, plus a `.deb` package.

## Changes since 1.1.0

* `install.sh` now writes the desktop entry `Icon=` as the full `.svg` path (works on more
  desktop environments for source installs).
* Documentation refresh: `PROGRESS.md` with the v1.1.0 release log, hardware evidence and
  backlog; docs asset names updated to 1.1.1.  All 1.1.0 highlights, tests and hardware
  verification results apply unchanged.

## Highlights

* **New: `sims4-mouse-panel` / `sims4-mousectl gui`** — a local web panel that opens
  in the browser on `127.0.0.1` (no vendor software, no Wine, no external JS/CSS).
  * Layout echoing Engine 3.2.6: configurations sidebar, ACTIONS column, mouse
    diagram with `TOP` / `LEFT` views and `B1`–`B5` / `LED` hotspots, CPI dial,
    polling-rate graph, bottom bar with `CONFIGS` / `LIVE PREVIEW ON` / `REVERT` /
    `SAVE`.
  * **Lighting**: LED dialog with saturation/value + hue picker, RGB/hex inputs,
    9 recent colours, Soft brightness (Low 35 % / Medium 65 % / High 100 %),
    effects **Steady**, **Color Shift** (5 presets: Aurora, Ember, Ocean, Spectrum
    and a Custom multi-stop gradient) and **Off**.
  * **Sensitivity (CPI)**: 400 / 800 / 1200 / 1600 via ring, arrows or arrow keys.
  * **Polling rate**: 125 / 250 / 500 Hz slider with waveform preview.
  * **Profiles**: multiple configurations saved to `~/.config/sims4-mousectl/panel.json`.
  * **Live preview**: edits apply immediately; toggle off to stage them until SAVE.
    `SAVE` writes the current colour to the mouse flash, `REVERT` restores the last
    saved settings.
* **New commands**: `sims4-mousectl gui`, `sims4-mouse-panel --port/--no-browser/--dry-run`,
  helper launcher `bin/sims4-mouse-panel`.
* **New protocol commands**: CPI preset (`03 00 LL`) and polling rate (`04 00 LL`),
  both mapped from the vendor descriptor / Engine UI.
* **Packaging**: `dist/sims4-mousectl_1.1.1_all.deb` (installs both commands, udev
  rule, desktop entry, icon, docs), reproducible source tarball and `SHA256SUMS`;
  the tag builds and publishes them automatically through GitHub Actions.
* **Tests & docs**: 93 unit tests, 30-check Playwright UI smoke test
  (`scripts/ui_smoke.py`), 11-check real-hardware `usbmon` verification
  (`scripts/hw_verify.py`), plus `docs/IMPLEMENTATION.md`, `TECHNICAL.md`,
  `TESTING.md`, `RELEASE.md` and `PROGRESS.md`.

## Assets

| File | Notes |
| --- | --- |
| `sims4-mousectl_1.1.1_all.deb` | Debian/Ubuntu package (`python3 >= 3.10`); installs `sims4-mousectl`, `sims4-mouse-panel`, udev rule, desktop entry |
| `sims4-mousectl-1.1.1.tar.gz` | source archive of the tag |
| `SHA256SUMS` | sha256 of both assets |

```sh
sudo apt install ./sims4-mousectl_1.1.1_all.deb
sims4-mouse-panel          # or: sims4-mousectl gui
sims4-mousectl info
```

## Verified on hardware (firmware 1.50)

* Steady colours and Off; 27 s visual demo of `rainbow`, `breathe`, `preset
  spectrum`, `preset aurora`, `shift` — all confirmed by the owner; LED returns to
  steady red and survives a replug after `--save`.
* Panel backend driven over HTTP while capturing USB with `usbmon`: Color Shift
  streams `07 00 RR GG BB` frames every 100.0 ms (14 frames / 1.3 s), steady colour
  is a colour frame followed by the all-zero stop frame, SAVE sends `09 00`.
* Polling 125 Hz measured at 124.4 Hz.  CPI levels and the 250/500 Hz settings are
  descriptor-derived; independent measurements are listed as future work in
  `docs/TESTING.md`.

## Known limitations

* Button remapping and macros are not implemented (a Windows-driver feature; use
  Linux input-layer tools such as `input-remapper` if needed).  The ACTIONS list
  and B1–B5 hotspots are visual parity only.
* Animations (Color Shift, breathe, rainbow) are streamed by the host at 10 fps;
  they stop when the panel/CLI exits, leaving the LED on its last colour.
* Brightness is software scaling; the mouse firmware has no brightness command.
* Single target device: `1038:1386` only (other SteelSeries mice use different
  protocols, see rivalcfg).

## Upgrading from 1.0.0

Nothing to migrate: profiles are a new file; `--save` settings on the mouse stay
valid.  `install.sh` now also links `sims4-mouse-panel` and installs a desktop entry.

> AI生成
