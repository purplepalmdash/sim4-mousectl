# Test documentation

Test levels, what they cover, how to reproduce them and the results recorded on
2026-12-27 (version 1.4.0 — adds 9 README translations; lighting protocol identical to 1.1.0; mouse firmware 1.50).

| Level | Location | Hardware needed | Result (2026-12-26) |
| --- | --- | --- | --- |
| Unit tests (`unittest`) | `tests/` | no | **106 tests OK** |
| Headless UI smoke (Playwright) | `scripts/ui_smoke.py` | no (dry-run panel) | **42/42 checks passed** (5 consecutive runs) |
| Real-hardware wire verification (`usbmon`) | `scripts/hw_verify.py` | mouse + usbmon | **11/11 checks passed** |
| Exploratory UI flows (Playwright) | manual session | no | passed (colour drag/hue, hex/RGB, custom stops, dial, slider, profiles, live preview, save/revert); folded into `ui_smoke.py` |
| Hardware visual checks | manual | mouse + eyes | steady colours, 27 s effect demo, flash persistence (see below) |
| CI | `.github/workflows/ci.yml` | GitHub runner | matrix Python 3.10–3.13, unit tests + dry-run smoke |

## 1. Unit tests

```sh
python3 -m unittest discover -s tests -v     # 106 tests, ~4 s, no hardware
```

| Module | Tests | What it exercises |
| --- | --- | --- |
| `tests/test_protocol.py` | 9 | 33-byte frame layout, `07 00 R G B` clamping, all-zero stop frame, save/firmware frames, firmware BCD parsing, CPI/polling frames and invalid values |
| `tests/test_colors.py` | 8 | `#RRGGBB` / `RGB` / `#RGB` / `rgb()` / names, invalid inputs, scaling, interpolation, HSV→RGB, comma-separated colour lists |
| `tests/test_effects.py` | 19 | cyclic and closed gradients, single/two-stop gradients, all five preset definitions, steady/breathe/rainbow/shift, interval clamp (10 ms rule), `plan_total_time` (repeat/duration), tick counts incl. non-integer periods |
| `tests/test_device.py` | 6 | `/sys/class/hidraw` scanning with fake sysfs (picks usage page `0xFFC0`, ignores other devices, fallback, missing device/sysfs), dry-run transport validation |
| `tests/test_cli.py` | 20 | every CLI subcommand under `--dry-run` with a patched transport: exact frame sequences for colour/off/save, colour parsing errors, preset/shift/breathe/rainbow frame counts and values, repeat/duration limits, quiet mode, bad options, usage errors |
| `tests/test_docs.py` | 2 | README editions for the 9 languages exist, are substantial, cross-link to all other language files and have no broken local relative links (`docs/…`, images, LICENSE, …) |
| `tests/test_panel.py` | 42 | state validation (field types, ranges, unknown fields), preset helpers, config store round-trip/corruption, controller lifecycle (startup frames, diff apply, brightness scaling, colorshift worker start/stop, live preview staging, save/revert/persistence, profile lifecycle, reconnect, invalid state), HTTP server (token, Host check, CSP, static path whitelist incl. locale JSON, JSON/413/415/404/400 errors, all action endpoints, body-size limit), launcher/CLI parsing incl. `--lang`, XDG config path, **tray helpers** (autostart entry round-trip + localized names, runtime file/live-URL reuse with live/dead PID + unreachable port, garbage handling, quick-action table, icon directory, tray parser defaults, `gui --tray --open --lang` forwarding), **i18n** (locale normalization + env detection, translator fallback/interpolation, locale-file key/placeholder parity for en/zh-CN/zh-TW/ja, quick-action label translation) |

CI fix note: the first CI run (commit `d500a43`) failed because the smoke step passed
`--quiet` after the subcommand and the Python 3.9 setup failed on the runner.  The
workflow now uses the corrected argument order and matrix `3.10`–`3.13`; the project
declares `requires-python = ">=3.10"` accordingly.

## 2. Headless UI smoke test

```sh
python3 scripts/ui_smoke.py                  # needs optional playwright + chromium
# exit codes: 0 pass, 1 fail, 77 skipped (playwright missing)
```

It starts an in-process **dry-run** panel server (temp config, random loopback port),
opens the page in headless Chromium and checks both rendered UI and recorded frames:

* page title, device pill (`Connected (dry-run)`), default TOP view;
* LED dialog opens from the LED chip; hex `19ff00` updates state and records
  `led_color_frame((25,255,0))`; R input; brightness `medium`;
* Color Shift: picker disabled, preset block visible, clicking `ember` updates state,
  every stream frame is `07 00 …`, clicking `custom` shows stop editors and a stop
  colour input updates `custom_colors[1]`; `Off` ends with the all-zero frame;
  Escape closes the dialog;
* CPI ring click selects 800 DPI, ArrowRight steps to 1200; polling tick selects 125 Hz;
* live preview off → CPI change produces no frames and status says “staged”; on →
  state re-applied; SAVE sends `09 00`; edit + REVERT restores the saved state;
* profiles: NEW (prompt → `Smoke Profile`) appears, switching back works, deleting a
  non-active profile works; LEFT view toggle; CONFIGS collapses sidebar; no console
  errors.

Recorded result: `UI SMOKE PASSED (30 checks)`; **8 consecutive runs passed** after the
race fix below.  Screenshots used in the READMEs were captured with the same page at
1366×820 (`docs/images/panel-main.png`, `panel-led-dialog.png`,
`panel-colorshift.png`).

**Race found and fixed during repeated runs:** a response to a discrete action (for
example toggling Live Preview) could arrive after a newer optimistic edit (a CPI click)
and overwrite that local edit, leaving the server on the previous CPI.  8 repeated
runs exposed it as an intermittent timeout at “live preview, save, revert” → “cpi 400”.
`doAction()` in `app.js` now compares a monotonic `localRev` counter against the value
captured before the request: when a newer local edit exists it adopts the fresh
device/profile/live-preview fields but keeps the optimistic `state`, which the pending
debounced sync sends to the server.  A labelled `wait_until` helper was added to the
smoke test to make any future failure name its condition.

## 3. Real-hardware wire verification (`scripts/hw_verify.py`)

```sh
sudo modprobe usbmon           # loading usbmon is required for the capture
sudo python3 scripts/hw_verify.py
```

Requires the mouse (`1038:1386`) and usbmon; it starts its own panel backend with a
temporary config, drives it over HTTP, parses `SET_REPORT` control transfers for the
vendor interface from `/sys/kernel/debug/usb/usbmon/3u`, and leaves the mouse in
steady red with the state saved to flash.  Latest run (firmware 1.50, devnum 9):

```
device 3-1 devnum 9, firmware 1.50
  ok   firmware query answered on the interrupt-IN endpoint
1. Color Shift preset 'spectrum'
  ok   received a continuous colour stream (15 frames in 1.35 s)
  ok   every stream frame is command 07 selector 00
  ok   frame spacing is 100 ms (deltas: [100.2, 100.0, 100.0, 100.0, 100.0, 100.1, 99.9, 100.0, 100.0, 100.0, 100.0, 100.0, 100.2])
  ok   stream starts at the first spectrum stop (black -> 0x0e red ramp)
2. Steady colour
  ok   steady colour frame 07 00 33 66 ff is sent (tail: ['07003366ff', '0000000000'])
  ok   the all-zero stop frame follows the colour frame
3. SAVE to flash
  ok   red colour frame sent (['0700ff0000', '0000000000', '0700ff0000', '0000000000', '0300010000', '0400020000', '0900000000'])
  ok   flash save frame 09 00 sent
  ok   state is steady red
  ok   saved snapshot is steady red
HARDWARE VERIFICATION PASSED (11 checks)
```

(The 15 frames vs the nominal 14 in 1.35 s include one boundary frame; the spacing
check uses the first 14 frames.)

Additional wire evidence collected earlier with the CLI:

* `sims4-mousectl preset ember --period 1.0 --duration 0.75` → `usbmon` showed 8
  colour frames `07 00 ff 4d …` → `… ff ab` at 100 ms spacing and a final zero frame.
* `sims4-mousectl info` → firmware reply `50 01` → `1.50`.

## 4. Hardware visual checks (earlier in the project, user-confirmed)

| Check | Result |
| --- | --- |
| Steady colours via `color` (red, green, blue, off, plumbob green `#19ff00`) | LED changed accordingly (red, green, off confirmed by the owner) |
| 27 s demo sequence: `rainbow` 6 s → `breathe cyan` 4 s → `preset spectrum` 4 s → `preset aurora` 8 s → `shift red,green,blue` 3 s → steady red | Owner watched live and confirmed: “全部看到了，符合预期” |
| Flash persistence: `color '#19ff00' --save`, unplug + replug | LED came back green steady (saved to flash); red was saved back afterwards |
| Panel steady colour on real hardware: set `#19ff00` through the panel UI | Snapshot showed steady `[25,255,0]`, applied, device online; frames verified via usbmon |

## 5. Polling rate / CPI measurements (partial, honest status)

* **125 Hz** was measured with `usbmon` while moving the mouse: 323 input-report
  completions over 2.588 s → **124.4 Hz** (matches 125 Hz).
* **500 Hz** window measured 279.5 Hz over 2.594 s; a following capture also showed
  reports spaced in 2 ms multiples, so the window was dominated by movement gaps.
  The owner asked to defer further measurements (“dpi什么的我们先不做”), so 250/500 Hz
  remain descriptor-derived (vendor descriptor: levels 1..4 = 1000/500/250/125;
  Engine UI offers 125/250/500 for this full-speed mouse with 2 ms endpoint interval).
* **CPI 400/800/1200/1600**: command layout and mapping come from the vendor
  descriptor/Engine UI; no independent movement-count measurement was performed.
  The commands are sent by the panel only when the user changes CPI.

## 5.0 README translations check (v1.4.0)

* `tests/test_docs.py` (2 tests, part of the 106-test suite) verifies that all nine README
  editions (`README.md` 简体中文, `README.zh-TW.md` 繁體中文, `README.en.md` English,
  `README.ja.md` 日本語, `README.fr.md` Français, `README.es.md` Español, `README.pt.md` Português,
  `README.ru.md` Русский, `README.ar.md` العربية) exist, are non-trivial, link to every other
  language's file and contain no broken local links (docs, images, LICENSE, …).
* Manual review: each new edition follows the same structure (intro, screenshot, feature list,
  installation via .deb and sources, app-menu/tray start-up, CLI examples, 9-language
  navigation bar, docs links, hardware-verification summary, limitations, license) and is
  linked from the top of the two original READMEs as well as from all translated editions.

## 5.1 Tray icon / application menu checks (v1.2.0, desktop session)

Environment: Ubuntu GNOME (Wayland), `gnome-shell-extension-appindicator` / ubuntu-appindicators enabled,
`python3-gi 3.48.2`, `gir1.2-ayatanaappindicator3-0.1`.  Recorded 2026-12-27.

**Automated helpers (unit tests):** `TrayHelperTests` (11 tests) cover the autostart file
(including `Name[zh_CN|zh_TW]`), runtime URL file/reuse rules, quick actions, locale
normalization/env detection, translator fallback/interpolation, locale-file completeness and
quick-action label translation; `LauncherTests.test_tray_parser_defaults` and
`test_cli_gui_passes_tray_flags` cover the CLI flags including `--lang`.  `python3 -m unittest
discover -s tests` → **106 tests OK**.

**Live desktop test (manual, dry-run and real device):**

```sh
./bin/sims4-mouse-tray --dry-run --config /tmp/tray-test.json --port 8790 --no-reuse   # real session $DISPLAY/$WAYLAND_DISPLAY
# real device:
env -u XDG_CONFIG_HOME ./bin/sims4-mouse-tray
```

| Check | Result |
| --- | --- |
| Interpreter hand-over: default `python3` has no `gi`; launcher re-execs | process shown as `/usr/bin/python3 -c … main_tray…`, server responds HTTP 200 |
| StatusNotifierItem registered | `gdbus` `RegisteredStatusNotifierItems` contains `:1.147@/org/ayatana/NotificationItem/sims4_mouse_panel`; menu exported at `com.canonical.dbusmenu` |
| Menu layout via DBusMenu `GetLayout` | Open Control Panel, status (`Connected (dry-run)` / `Connected · fw 1.50`), separator, Quick Lighting → Steady Red/Steady Sims Green/Steady Blue + Color Shift Aurora/Ember/Ocean/Spectrum + LED Off, Start on Login (check item), Quit |
| Quick Lighting via DBusMenu `Event` (Steady Blue / Aurora / LED Off) | HTTP state changed to `steady [0,0,255]` → `colorshift aurora` → `off`; real tray: Steady Blue applied, device online & applied true |
| Start on Login toggle (real tray, real user config) | ON: `~/.config/autostart/sims4-mouse-tray.desktop` written with `Exec=/home/test/.local/bin/sims4-mouse-tray`, `Icon=sims4-mouse-panel`, `X-GNOME-Autostart-enabled=true`; OFF: file removed |
| Single-instance reuse | while tray runs, `sims4-mouse-panel --no-browser` prints “a tray instance is already running — URL” and exits 0; `sims4-mouse-tray --open` likewise; only one python process, same URL |
| Quit via menu and SIGTERM | process exits, runtime JSON removed, HTTP port closed; tray log flushed |
| Desktop entries | `desktop-file-validate` passes for both `sims4-mouse-panel.desktop` (`Exec=…/sims4-mouse-tray --open`) and `sims4-mouse-tray.desktop` (`Exec=…/sims4-mouse-tray`); icon path full `.svg` |
| Real device after tests | restored to steady red + saved by `scripts/hw_verify.py` (11/11 checks passed again) |

Note: when launching the tray from a shell whose `XDG_CONFIG_HOME` is overridden (as in the agent session),
autostart/panel files go to that XDG config dir; the desktop environment launches it with the normal
`~/.config`.  The tray respects `XDG_CONFIG_HOME` by design.

### Tray / launcher i18n checks (v1.3.0, desktop session)

| Check | Result |
| --- | --- |
| Browser auto-detection | Chromium with `locale=zh-CN` and no stored choice opened the panel in Simplified Chinese (`#langSelect` = `zh-CN`, title `The Sims 4 Config - 模拟人生 4 鼠标配置`) |
| URL override | `?lang=zh-TW` → `#langSelect` = `zh-TW`, `#revertBtn` = `還原`; `?lang=ja` → `元に戻す` |
| Switcher + persistence + dynamic strings | Playwright UI smoke checks (#30–#41): selector option list, zh-CN live label / CPI heading / title / `<html lang>` / dialog title / preset names / effect segment, reload keeps zh-CN, zh-TW dialog title `燈光`, ja live label, back to English — all pass in 5 consecutive runs |
| Tray menu localization (`LANG=zh_CN.UTF-8`, dry-run tray + DBusMenu) | labels: `打开控制面板`, `已连接 （干跑）`, `快捷灯光`, `红色常亮`, `模拟人生绿常亮`, `蓝色常亮`, `色彩渐变：极光/余烬/海洋/光谱`, `关闭灯光`, `登录时启动`, `退出`; tray title/status log in Chinese |
| Non-default tray must not hijack the runtime file | after adding the `advertise` flag, starting a `--dry-run --config … --port 8792 --no-reuse` tray left the running default tray's `sims4-mousectl-tray.json` untouched (verified) |
| Locale completeness | unit test compares flattened key sets & `{placeholder}` sets of zh-CN / zh-TW / ja against en — identical |

Note: a tray instance started from the application menu by the owner during v1.2.0 continued running
with the old (English) menu labels while the web panel it serves already picked up the new static
i18n assets; quitting and re-launching the tray loads the localized menu (expected behaviour).

## 6. Regression checklist

Before a release:

1. `python3 -m unittest discover -s tests -v` → all pass.
2. `python3 scripts/ui_smoke.py` → `UI SMOKE PASSED (42 checks)` (requires playwright).
3. `sh -n install.sh && sh -n scripts/build-deb.sh && sh -n scripts/build-release.sh`.
4. `python3 scripts/hw_verify.py` with the mouse attached → 11 checks pass.
5. Tray check in a desktop session: `sims4-mouse-tray` shows the indicator, menu actions work,
   `sims4-mouse-panel` reuses the running instance, Quit exits cleanly (see §5.1); with
   `LANG=zh_CN.UTF-8` the tray menu labels are Chinese; `--lang` forces a language.
6. `desktop-file-validate` on both installed `.desktop` entries; `bash scripts/build-release.sh`
   and inspect the `.deb` with `dpkg-deb --info`, `dpkg-deb --contents`; extract and run the
   wrappers (see `docs/RELEASE.md`).
7. Push the tag and confirm GitHub Actions CI + Release workflows succeed.

Known gaps / future test ideas: CPI count-ratio measurement with a ruler, a
steady-duration polling capture at 250/500 Hz, long-running stress test of the
effect thread, Firefox/Safari manual pass of the panel UI (only Chromium automated
today), packaging install in a disposable VM (`lintian` clean), tray test on KDE/XFCE
(GNOME Wayland + AppIndicator extension covered here).

> AI生成
