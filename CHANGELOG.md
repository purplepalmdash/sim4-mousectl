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

* On a real 1038:1386 mouse with firmware 1.50: steady colour, off, firmware query, `--save`
  persistence across a replug, and a visual check of all lighting effects (`rainbow`, `breathe`,
  `preset spectrum`, `preset aurora`, `shift`) — every effect looked as expected.
* Frame format and timing derived from the SteelSeries Engine 3 device descriptors (3.3.3, 3.4.0,
  3.12.0): color-shift frames are `07 00 RR GG BB` streamed every 100 ms, closed by the all-zero
  frame; confirmed on the wire with usbmon.

> AI生成
