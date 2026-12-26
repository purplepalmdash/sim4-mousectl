# Changelog

All notable changes to this project are documented here.  The format loosely follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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

* Steady colour, off, firmware query and the 10 Hz colour-shift frame stream against a real
  1038:1386 mouse with firmware 1.50; frame format derived from the SteelSeries Engine 3 device
  descriptors (3.3.3, 3.4.0, 3.12.0).

> AI生成
