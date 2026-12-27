# Contributing

Thanks for taking a look at sims4-mousectl / sims4-mouse-panel!

## Quick start

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
python3 -m unittest discover -s tests -v      # 106 tests, ~4 s, no hardware
./bin/sims4-mousectl --dry-run color red
python3 scripts/ui_smoke.py                   # optional Playwright UI smoke test (42 checks)
```

No hardware is needed for unit tests, `--dry-run`, or the UI smoke test.  `scripts/hw_verify.py`
needs the mouse plus `usbmon` and is meant for release checks.

## Reporting issues

Please include:

* output of `sims4-mousectl info` and `lsusb -d 1038:1386 -v`;
* the command or panel action you ran and the complete output (for the panel: browser, whether the
  panel shows `Connected` or `Device offline`, any toast/console message);
* whether the udev rule was installed or you used `sudo`.

If a lighting effect or sensor setting looks wrong on your mouse, describe what you see versus
what you expected — `docs/protocol.md` and `docs/TESTING.md` list what has (and has not) been
verified on real hardware.

## Pull requests

* Keep the runtime dependency-free: Python standard library only (Playwright is optional, for
  `scripts/ui_smoke.py`; the browser UI must not load external resources).
* Add or update tests for behaviour changes (`tests/`, `scripts/ui_smoke.py` for UI flows; tray
  helpers live in `tests/test_panel.py::TrayHelperTests` and are tested live in a desktop session).
* Run the regression checklist in `docs/TESTING.md`; update docs (`IMPLEMENTATION`, `TECHNICAL`,
  `TESTING`, `RELEASE`, `PROTOCOL`, `CHANGELOG`, `PROGRESS`) alongside the code.
* Packaging: run `scripts/build-deb.sh`, inspect with `dpkg-deb --info/--contents` and test the
  extracted tree (see `docs/RELEASE.md`).
* Use Conventional Commit messages (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, …).
* Keep the dual-remote layout in mind: `origin` is GitHub (`purplepalmdash/sim4-mousectl`), `gitee`
  is Gitee (`dash1218/sim4-mousectl`).  Tags `v*` trigger the release workflow.

## Translations

UI and tray strings live in `sims4_mousectl/panel/static/locale-<code>.json` (currently `en`,
`zh-CN`, `zh-TW`, `ja`).  To add or improve a language:

1. copy `locale-en.json` to `locale-xx.json` and translate every value (keep `{name}`, `{fw}`
   placeholders intact);
2. add the code to `LOCALES` in `panel/static/app.js` and `panel/tray.py` (and to the `--lang`
   choices in `panel/launcher.py` and `cli.py`; optionally add `Name[xx]` / `Comment[xx]` to
   `packaging/*.desktop.in`);
3. run `python3 -m unittest discover -s tests` — `test_locale_files_are_complete_and_consistent`
   checks key/placeholder parity against English.

### README translations

README editions exist for 简体中文 (`README.md`), 繁體中文 (`README.zh-TW.md`), English
(`README.en.md`), 日本語 (`README.ja.md`), Français (`README.fr.md`), Español (`README.es.md`),
Português (`README.pt.md`), Русский (`README.ru.md`) and العربية (`README.ar.md`).  Each file
links to all other language files at the top.  To add or improve an edition, translate from
`README.en.md` / `README.md`, add the navigation link line to the new file and to the other
editions, then run `python3 -m unittest tests.test_docs` (or the full suite) — it checks that
every language file exists, cross-links to all others and has no broken local links.

## Scope

This project targets the SteelSeries “The Sims 4 Gaming Mouse” (1038:1386) only.  Other
SteelSeries mice use different protocols; please contribute those to
[rivalcfg](https://github.com/flozz/rivalcfg) or the respective project instead.  Button
remapping/macros are out of scope (OS input layer).

By contributing you agree that your contributions are licensed under the MIT License.

> AI生成
