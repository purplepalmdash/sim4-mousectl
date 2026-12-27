# Progress — sims4-mousectl

Working progress log for the project (last updated: 2026-12-27).

* Device: SteelSeries “The Sims 4 Gaming Mouse” (USB `1038:1386`, firmware `1.50`)
* Repositories (dual remote):
  * GitHub `git@github.com:purplepalmdash/sim4-mousectl.git` (`origin`)
  * Gitee `git@gitee.com:dash1218/sim4-mousectl.git` (`gitee`)
* Latest release: **v1.4.0** (v1.0.0, v1.1.0, v1.1.1, v1.2.0, v1.3.0 and v1.4.0 are all published to both remotes)

## Status board

| Track | State | Evidence / location |
| --- | --- | --- |
| Protocol reverse engineering (Engine 3.3.3 / 3.4.0 / 3.12.0 descriptors + device probing) | ✅ done | `docs/protocol.md` |
| CLI + library v1.0.0 (`color`/`off`/`preset`/`shift`/`breathe`/`rainbow`/`save`/`info`/`list`) | ✅ done, pushed | tag `v1.0.0` on both remotes |
| Real-hardware visual checks (steady colours, 27 s effect demo, flash persistence) | ✅ done | `docs/TESTING.md` §4 |
| CI smoke fix (arg order, Python 3.10–3.13) | ✅ done, pushed (`391b814`) | GitHub Actions |
| Graphical panel `sims4-mouse-panel` (backend + web UI, Engine 3.2.6 style) | ✅ done | `sims4_mousectl/panel/`, `docs/IMPLEMENTATION.md` |
| Panel unit tests (31 new; 93 total) | ✅ 93 OK | `tests/test_panel.py` |
| Playwright headless UI smoke test (42 checks, incl. i18n) | ✅ 42/42 (5 consecutive runs) | `scripts/ui_smoke.py` |
| Real-hardware panel wire verification (`usbmon`, 11 checks) | ✅ 11/11 | `scripts/hw_verify.py` |
| Docs: IMPLEMENTATION / TECHNICAL / TESTING / RELEASE / PROGRESS / RELEASE_NOTES; README (zh+en), protocol, CHANGELOG, CONTRIBUTING | ✅ written | `docs/`, root files |
| Screenshots (main, LED dialog, Color Shift dialog) | ✅ in repo | `docs/images/*.png` |
| Packaging: deb build script, packaging templates, release workflow | ✅ built & extracted-tested | `scripts/build-deb.sh`, `dist/` |
| v1.1.0 commit + tag + push to GitHub & Gitee + release verification | ✅ done — release published, CI/Release workflows green | see “Release log” below |
| v1.1.1 patch release (install.sh desktop icon path fix + docs) | ✅ done — release published, CI/Release workflows green | see “Release log” below |
| v1.2.0: resident tray icon (`sims4-mouse-tray`, GTK3/Ayatana AppIndicator), two application-menu entries, Quick Lighting, Start on Login, single-instance reuse | ✅ implemented & tested (100 unit tests, real GNOME desktop tray session) | `panel/tray.py`, `packaging/sims4-mouse-*.desktop.in`, `docs/TESTING.md` §5.1 |
| v1.2.0 release: commit + tag + push to GitHub & Gitee + CI/Release verification | ✅ done — release published, CI/Release workflows green | see “Release log” |
| v1.3.0: i18n — English / 简体中文 / 繁體中文 / 日本語 for web panel + tray, auto-detect, switcher, `?lang=`/`--lang`, localized desktop/autostart entries, shared locale JSON files | ✅ implemented & tested (106 unit tests, 42-check UI smoke, desktop-session checks) | `panel/static/locale-*.json`, `app.js`, `tray.py`, `docs/TESTING.md` |
| v1.3.0 release: commit + tag + push + CI/Release verification | ✅ done — release published, CI/Release workflows green | see “Release log” |
| v1.4.0: README translations in 9 languages with cross-language navigation (zh-CN, zh-TW, en, ja, fr, es, pt, ru, ar), link-integrity test (106 unit tests), localized READMEs in deb | ✅ implemented & tested | `README*.md`, `tests/test_docs.py`, `docs/TESTING.md` §5.0 |
| v1.4.0 release: commit + tag + push + CI/Release verification | ✅ done — release published, CI/Release workflows green | see “Release log” |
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
8. **Release v1.1.0 / v1.1.1** — see log below.
9. **Tray icon & menu launchers (v1.2.0, 2026-12-27)** — owner asked for an application-menu launch
   entry and/or a resident taskbar/tray icon.  Added `panel/tray.py` (GTK3 + Ayatana AppIndicator,
   lazy `gi` import, automatic hand-over to `/usr/bin/python3` with PyGObject when the current
   Python lacks it, browser-panel fallback), `sims4-mouse-tray` entry points (bin/console/deb),
   two desktop entries (“Sims 4 Mouse Panel” → tray `--open`; “Sims 4 Mouse Tray” → tray only),
   tray menu (Open Control Panel, status line, Quick Lighting submenu, Start on Login toggle,
   Quit), single-instance runtime URL file, `--tray/--open/--no-reuse` flags on
   `sims4-mouse-panel` & `sims4-mousectl gui`, deb `Recommends` for `python3-gi` +
   `gir1.2-ayatanaappindicator3-0.1`.  Verified: 100 unit tests (7 new tray helper tests),
   real GNOME Wayland session — SNI registered (`…/org/ayatana/NotificationItem/sims4_mouse_panel`),
   DBusMenu layout inspected, Quick Lighting actions applied to the real mouse (Steady Blue),
   Start on Login wrote/removed `~/.config/autostart/sims4-mouse-tray.desktop`, re-launch reused
   the running tray URL, Quit/SIGTERM exited cleanly and removed the runtime file; desktop entries
   pass `desktop-file-validate`; `hw_verify.py` 11/11 passed again afterwards (mouse left steady
   red + saved).

## Release log

### v1.1.0 — 2026-12-26 (published)

* Release commit **`5b1c6fa`** (`docs: 使用近似尺寸描述 1.1.0 发布包…`), annotated tag
  **`v1.1.0`** (`a2dfb579…`); `main` and the tag were pushed to both remotes:
  * GitHub `origin`: `main` → `5b1c6fa`, `v1.1.0` pushed;
  * Gitee `gitee`: `main` → `5b1c6fa`, `v1.1.0` pushed.
* GitHub Actions:
  * CI (Python 3.10–3.13 matrix, unit tests + dry-run smoke) — **success** for `5b1c6fa`
    on `main` and on the `v1.1.0` tag push;
  * Release workflow (`v*` tag) — **success**; GitHub Release
    <https://github.com/purplepalmdash/sim4-mousectl/releases/tag/v1.1.0> published by
    `github-actions[bot]` with:
    * `sims4-mousectl_1.1.0_all.deb` — 68,180 bytes,
      sha256 `70c168886371381150ca8ed5c7b8af2b31feae76817629944f14ffeb3caed86f`
    * `sims4-mousectl-1.1.0.tar.gz` — 438,470 bytes,
      sha256 `d7e74dbe757d06d06db1bdd1b988c5f74b272c8f4470c488186efb4a0ecd2a97`
    * `SHA256SUMS` — 189 bytes (canonical checksums for the GitHub-hosted assets)
  * Local `dist/` build of the same tag differs slightly in `.deb` size/hash (dpkg-deb
    version on the runner); the source tarball hash matches.  Use the published
    `SHA256SUMS` for downloads.
* History note: the intermediate commit `391b814` had a red CI run because its smoke step
  already referenced `bin/sims4-mouse-panel` / `gui` before those files were committed in
  the v1.1.0 feature commit; every run after the feature commit is green.
* Gitee: mirrors code, `main` and tag `v1.1.0` (GitHub Release assets are the canonical
  binary downloads; Gitee has no token configured in CI for automatic asset upload).
* Final local device state: steady red, saved to flash (verified by `scripts/hw_verify.py`).

### v1.1.1 — 2026-12-26 (published, latest)

* Release commit **`23ec989`**, annotated tag **`v1.1.1`** (`7cb70542…`); `main` and tag
  pushed to both remotes (`origin` GitHub, `gitee`).
* Contents since 1.1.0: `install.sh` desktop entry `Icon=` uses the full `.svg` path
  (`c02c0b2`), release log + docs/version bump to 1.1.1.
* GitHub Actions for `23ec989`: CI #7 (main) and CI #8 (tag `v1.1.1`) **success**;
  Release #2 **success**.
* GitHub Release <https://github.com/purplepalmdash/sim4-mousectl/releases/tag/v1.1.1>
  assets (from the release page):
  * `sims4-mousectl_1.1.1_all.deb` — ≈ 67 KB,
    sha256 `67e87c3e23905276d6c668d439d153b1b7e7e446dbd7f61a8f6f0d9e49b642be`
  * `sims4-mousectl-1.1.1.tar.gz` — 429 KB,
    sha256 `ee037fb13cbcbf95e9e35b6ff304287e9ffc08ac94179b02140f81b587a0c010`
    (matches the local `dist/` build)
  * `SHA256SUMS` — sha256 `b4323b3182bf45358fb8ac8fa8346d2dfab435340b767e533433f0947def4f07`
* Local `dist/` build of `23ec989`: deb 68,684 bytes sha256 `e4b05137…45f58`, source
  tarball 439,505 bytes sha256 `ee037fb1…0c010`.  The `.deb` hash differs from the runner
  build (dpkg-deb version), so use the GitHub-hosted `SHA256SUMS` for downloads.
* Gitee mirrors `main` = `23ec989` and tag `v1.1.1` (release assets remain canonical on
  GitHub).

### v1.2.0 — 2026-12-27 (published, latest)

* Contents: resident tray icon + application-menu launchers (`sims4-mouse-tray`, two desktop
  entries), tray quick lighting/status/Start on Login/Quit, single-instance reuse, tray tests &
  docs; see `CHANGELOG.md` and `RELEASE_NOTES.md`.
* Release commit **`889c1bf`** (`docs: 托盘图标/应用菜单/自启动/单实例文档与 v1.2.0 发布说明`),
  annotated tag **`v1.2.0`**; `main` and tag pushed to both remotes (`origin` GitHub + `gitee`).
* GitHub Actions for `889c1bf`: CI #10 (main) and CI #11 (tag `v1.2.0`) **success**;
  Release #3 **success**.
* GitHub Release <https://github.com/purplepalmdash/sim4-mousectl/releases/tag/v1.2.0> assets:
  * `sims4-mousectl_1.2.0_all.deb` — ≈ 77 KB,
    sha256 `4b3f7b805eba584794235da111045105da7cde62629c210ec561983d559fd874`
  * `sims4-mousectl-1.2.0.tar.gz` — 443 KB,
    sha256 `0e2021c35c0cdd712df2c83d00d5eb882ecbf650b9fc4cd4a1a0726fe6142d32`
    (matches the local `dist/` build)
  * `SHA256SUMS` — sha256 `e0e02e01a5ab5deb8402b6f87e84b23bfd2f427e1d6f0907baa0693069ada74d`
* Local `dist/` build of `889c1bf`: deb 78,520 bytes sha256 `5f95417a…cd05`, source tarball
  453,980 bytes sha256 `0e2021c3…2d32` (use the GitHub-hosted `SHA256SUMS` for downloads).
* Gitee mirrors `main` = `889c1bf` and tag `v1.2.0`; local desktop entries/symlinks were updated
  with `install.sh` (Sims 4 Mouse Panel → `sims4-mouse-tray --open`, Sims 4 Mouse Tray →
  `sims4-mouse-tray`).  Device left steady red + saved (`hw_verify.py` 11/11 after the tray
  measurements; `usbmon` module was reloaded after the overnight reboot).

10. **i18n / 多语种 (v1.3.0, 2026-12-27)** — owner asked for Chinese translation / i18n settings for users of
    other languages.  Added shared locale JSON files (`locale-en.json`, `locale-zh-CN.json`, `locale-zh-TW.json`,
    `locale-ja.json`) consumed by both the web panel and the tray; web UI auto-detects `navigator.languages`,
    title-bar globe dropdown switches live + persists in `localStorage`, `?lang=` URL & `--lang` launch override;
    tray/autostart follows `LANG`/`LC_ALL`/`LANGUAGE` (or `--lang`), preset names translated; desktop templates
    carry `Name/Comment[zh_CN|zh_TW|ja]`; 4 new unit tests (104 total) enforce locale key/placeholder parity;
    UI smoke extended to 42 checks (zh-CN/zh-TW/ja/en switching, dynamic strings, reload persistence).
    Desktop-session checks: Chromium locale zh-CN auto-selected Chinese; `?lang=zh-TW` → `還原`, `?lang=ja` →
    `元に戻す`; tray with `LANG=zh_CN.UTF-8` showed Chinese DBusMenu labels (`打开控制面板`, `快捷灯光`,
    `色彩渐变：极光`, …).  Fixed a runtime-file clobber found while testing: non-default trays (`--dry-run`/
    custom config/port/`--no-reuse`) no longer write or clear `sims4-mousectl-tray.json` (`advertise` flag);
    the URL of the owner's already-running tray (pid 27113) was restored.  The owner's running tray still shows
    the pre-update English menu until restarted; the web panel it serves already uses the new i18n assets.

### v1.3.0 — 2026-12-27 (published, latest)

* Contents: i18n for web panel + tray (English / 简体中文 / 繁體中文 / 日本語), language switcher,
  `?lang=`/`--lang`, localized desktop/autostart entries, shared locale JSON, completeness tests,
  runtime-file `advertise` fix; see `CHANGELOG.md` / `RELEASE_NOTES.md`.
* Release commit **`5f43e55`**, annotated tag **`v1.3.0`**; `main` and tag pushed to both remotes
  (`origin` GitHub + `gitee`).
* GitHub Actions for `5f43e55`: CI #13 (main) and CI #14 (tag `v1.3.0`) **success**;
  Release #4 **success**.
* GitHub Release <https://github.com/purplepalmdash/sim4-mousectl/releases/tag/v1.3.0> assets:
  * `sims4-mousectl_1.3.0_all.deb` — ≈ 90 KB,
    sha256 `6c70132e4a7f6190e1a8d153c82640cbb0a55e8bf6e5d03a6f9aca1f065e9356`
  * `sims4-mousectl-1.3.0.tar.gz` — 462 KB,
    sha256 `b738c8c52a6968c69a3b5256434a00130487f86657296842e10395970cba45c2`
    (matches the local `dist/` build)
  * `SHA256SUMS` — sha256 `24be3c12e908f670229015a9a1e10bb7b6d8d45f41b53a618af758f9be4c1069`
* Local `dist/` build of `5f43e55`: deb 92,188 bytes sha256 `ca99d0d3…96fa`, source tarball
  473,538 bytes sha256 `b738c8c5…45c2` (use the GitHub-hosted `SHA256SUMS` for downloads).
* Gitee mirrors `main` = `5f43e55` and tag `v1.3.0`; local `install.sh` rerun (desktop entries now
  carry `zh_CN`/`zh_TW`/`ja` names, tray launcher and symlinks refreshed).  Device left steady red
  + saved (`hw_verify.py` 11/11 passed before tagging; tray/panel tests used dry-run or the same
  red state).
* Note: the tray launched by the owner earlier (pid 27113, v1.2.0 code) was left running untouched;
  its web panel already serves the new i18n assets, its tray menu switches to the localized labels
  after restarting the tray.  Its runtime URL entry was restored (`pid 27113 → :40321`).

11. **README 多语种翻译 (v1.4.0, 2026-12-27)** — 按需求新增 9 种语言的 README：简体中文（`README.md`）、
    繁體中文（`README.zh-TW.md`）、English（`README.en.md`）、日本語（`README.ja.md`）、Français（`README.fr.md`）、
    Español（`README.es.md`）、Português（`README.pt.md`）、Русский（`README.ru.md`）、العربية（`README.ar.md`）；
    每份文档顶部均有指向其它全部语种的导航行，两份原始 README 同步更新；新增 `tests/test_docs.py`（2 项，
    共 106 项单测）校验各语言文档存在、互相引用且本地链接无断链；deb 文档目录包含全部 9 份 README。

### v1.4.0 — 2026-12-27 (published, latest)

* Contents: README translations for 9 languages with cross-language nav, link-integrity test
  (`tests/test_docs.py`, 106 unit tests total), all 9 READMEs shipped in the .deb; see
  `CHANGELOG.md` / `RELEASE_NOTES.md`.
* Release commit **`c91f7a4`**, annotated tag **`v1.4.0`**; `main` and tag pushed to both remotes
  (`origin` GitHub + `gitee`).
* GitHub Actions for `c91f7a4`: CI #16 (main) and CI #17 (tag `v1.4.0`) **success**;
  Release #5 **success**.
* GitHub Release <https://github.com/purplepalmdash/sim4-mousectl/releases/tag/v1.4.0> assets:
  * `sims4-mousectl_1.4.0_all.deb` — 107 KB,
    sha256 `d0aa597315a771d0868d0897a2bac4d6b2f5a79b4a0555a2a54cb23d26e9e524`
  * `sims4-mousectl-1.4.0.tar.gz` — 487 KB,
    sha256 `32b09532a834e5f3b96c022a6ceca16ecede4dbfe8620bdb3b84220cf4d88e36`
    (matches the local `dist/` build)
  * `SHA256SUMS` — sha256 `f648d9abaa573ce1444539c378815c5dd1ff88bedfde7ae9b58b4482bac0022f`
* Local `dist/` build of `c91f7a4`: deb 109,568 bytes sha256 `4bb57384…2a7a`, source tarball
  498,954 bytes sha256 `32b09532…8e36` (use the GitHub-hosted `SHA256SUMS` for downloads).
* Gitee mirrors `main` = `c91f7a4` and tag `v1.4.0`.  Device untouched during this docs-only
  release and remains steady red + saved.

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
