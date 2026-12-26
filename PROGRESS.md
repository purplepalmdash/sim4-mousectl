# Progress — sims4-mousectl

Working progress log for the project (last updated: 2026-12-26, evening session).

* Device: SteelSeries “The Sims 4 Gaming Mouse” (USB `1038:1386`, firmware `1.50`)
* Repositories (dual remote):
  * GitHub `git@github.com:purplepalmdash/sim4-mousectl.git` (`origin`)
  * Gitee `git@gitee.com:dash1218/sim4-mousectl.git` (`gitee`)
* Current release target: **v1.1.0** (v1.0.0 already published to both remotes)

## Status board

| Track | State | Evidence / location |
| --- | --- | --- |
| Protocol reverse engineering (Engine 3.3.3 / 3.4.0 / 3.12.0 descriptors + device probing) | ✅ done | `docs/protocol.md` |
| CLI + library v1.0.0 (`color`/`off`/`preset`/`shift`/`breathe`/`rainbow`/`save`/`info`/`list`) | ✅ done, pushed | tag `v1.0.0` on both remotes |
| Real-hardware visual checks (steady colours, 27 s effect demo, flash persistence) | ✅ done | `docs/TESTING.md` §4 |
| CI smoke fix (arg order, Python 3.10–3.13) | ✅ done, pushed (`391b814`) | GitHub Actions |
| Graphical panel `sims4-mouse-panel` (backend + web UI, Engine 3.2.6 style) | ✅ done | `sims4_mousectl/panel/`, `docs/IMPLEMENTATION.md` |
| Panel unit tests (31 new; 93 total) | ✅ 93 OK | `tests/test_panel.py` |
| Playwright headless UI smoke test (30 checks) | ✅ 30/30 (repeated 4×) | `scripts/ui_smoke.py` |
| Real-hardware panel wire verification (`usbmon`, 11 checks) | ✅ 11/11 | `scripts/hw_verify.py` |
| Docs: IMPLEMENTATION / TECHNICAL / TESTING / RELEASE / PROGRESS / RELEASE_NOTES; README (zh+en), protocol, CHANGELOG, CONTRIBUTING | ✅ written | `docs/`, root files |
| Screenshots (main, LED dialog, Color Shift dialog) | ✅ in repo | `docs/images/*.png` |
| Packaging: deb build script, packaging templates, release workflow | ✅ built & extracted-tested | `scripts/build-deb.sh`, `dist/` |
| v1.1.0 commit + tag + push to GitHub & Gitee + release verification | 🔄 in progress at time of writing — see “Release log” below | |
| Restore mouse to steady red + flash saved | ✅ done after every hardware test | `scripts/hw_verify.py` leaves red saved |

## Timeline (2026-12-26)

1. **Protocol phase** — broke down the mouse's HID interface 0 (`0xFFC0`) commands with the
   help of the decrypted SteelSeries Engine 3 device descriptors and hardware probing:
   `07 00 R G B` colour, all-zero stop frame, `09 00` flash save, `10 00` firmware (`50 01` →
   1.50); discovered that Color Shift is a 10 Hz host stream (sequencer `Sleep(100)`), mapped the
   sequence-template rewrite offsets to the chunk layout, and derived CPI (`03 00 LL`) and
   polling (`04 00 LL`) frames.  (One exploratory `01 00` reset re-enumerated the mouse; LED was
   restored with a fresh colour + stop frame and red saved back to flash.)
2. **CLI v1.0.0** — package, CLI, udev rule, `install.sh`, 60 unit tests, docs; owner confirmed
   static colours, a 27 s multi-effect demo and `--save` persistence across a replug; pushed
   `v1.0.0` to GitHub and Gitee.  Owner installed the udev rule locally (no sudo needed since).
3. **CI repair** — first GitHub Actions run failed (smoke step argument order, Python 3.9 setup);
   fixed workflow (matrix 3.10–3.13, `--quiet` before the subcommand) and pushed `391b814`.
4. **Graphical panel v1.1.0** — implemented `panel.state`, `panel.controller` (threaded 10 Hz
   colour stream, diff apply, profiles, live preview/save/revert), `panel.server` (loopback,
   token, Host check, CSP, strict JSON), static UI (original SVG mouse TOP/LEFT views, hotspots,
   LED dialog with picker/history/brightness/5 Color Shift presets/Off, CPI dial, polling
   waveform+slider, profiles, bottom bar), launcher + `sims4-mousectl gui` + `bin/sims4-mouse-panel`.
   Verified: 93 unit tests, 30-check Playwright UI smoke (8 consecutive passes after fixing an
   optimistic-edit/action-response race with a monotonic `localRev` guard found during repeated
   runs), exploratory Playwright flows, screenshot review at 1366×820 / 1280×800 / 1024×768.
5. **Panel on real hardware** — real panel server connected (firmware 1.50) and applied steady
   green via the UI (state applied, device online); `usbmon` captures confirmed: Color Shift
   14 frames / 1.3 s at 100.0 ms spacing, steady blue `07 00 33 66 ff` + all-zero stop frame,
   SAVE (`09 00`), final red steady + saved.  Scripted as `scripts/hw_verify.py` → 11/11 checks.
6. **Polling measurement** — 125 Hz setting measured 124.4 Hz (323 completions / 2.588 s);
   a 500 Hz window gave 279.5 Hz because of movement gaps; owner asked to defer further
   measurements (“dpi什么的我们先不做”), so 250/500 Hz + CPI stay descriptor-derived.
7. **Docs & packaging** — IMPLEMENTATION, TECHNICAL, TESTING, RELEASE, PROGRESS,
   RELEASE_NOTES, README zh/en rewrite, protocol/CHANGELOG/CONTRIBUTING updates, screenshots;
   `scripts/build-deb.sh`, `scripts/build-release.sh`, `packaging/deb/*`, release workflow,
   `.deb` built and extraction-tested (wrapper commands + `dpkg-deb --info/--contents`).
8. **Release** — see log below.

## Release log

*(filled in after the final commit/tag push — check `git log --oneline -5` and
<https://github.com/purplepalmdash/sim4-mousectl/releases>)*

* v1.1.0: pending push at the time this file was first written; the push, tag and GitHub
  Actions release workflow are executed immediately afterwards from the same session.

## Verified on hardware (summary)

| Check | Result |
| --- | --- |
| Firmware query | `50 01` → `1.50` |
| Steady colour / Off (visual) | confirmed (red, green, blue, off, `#19ff00`) |
| 27 s effect demo (visual) | owner: “全部看到了，符合预期” |
| Flash save + unplug/replug | green stayed after replug; red saved back |
| CLI `usbmon` | `07 00 RR GG BB` frames @ 100 ms, zero stop frame |
| Panel `usbmon` (`hw_verify.py`) | 11/11 checks (stream, stop, save, red saved) |
| Polling 125 Hz | 124.4 Hz measured; 250/500 and CPI not independently measured |

## Known limits / backlog

* Button remapping and macros are not implemented (driver-level on Windows; use Linux input-layer
  tools).  ACTIONS list / B1–B5 hotspots are layout parity only.
* CPI levels (400/800/1200/1600) and exact 250/500 Hz polling rates still need an independent
  measurement (movement-count ratio with a ruler; steady motion capture at 250/500 Hz).
* Animations need the panel/CLI process running (host-streamed at 10 fps); brightness is software
  scaling because the firmware has no brightness command.
* Browser coverage: automated UI test only runs on Chromium today; Firefox manual pass welcome.
* Packaging: `lintian` clean run and install test in a disposable VM/container not done yet.
* GitHub repository Topics/description/Homepage are set on GitHub's web UI by the owner.

> AI生成
