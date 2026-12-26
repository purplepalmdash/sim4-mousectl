# sims4-mousectl

Linux lighting control for the **SteelSeries “The Sims 4 Gaming Mouse”** (USB `1038:1386`).

SteelSeries Engine and SteelSeries GG are Windows-only, so this mouse’s 16.8-million-colour LED
sits unused on Linux. `sims4-mousectl` talks to the mouse’s HID interface directly over
`/dev/hidraw*`: no Wine, no vendor software, no third-party Python packages.

[![CI](https://github.com/purplepalmdash/sims4-mousectl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/purplepalmdash/sims4-mousectl/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

English | [简体中文](README.md)

## What it can do

| Lighting effect | Command |
| --- | --- |
| Steady colour (any 24-bit RGB) | `sims4-mousectl color '#19ff00'` |
| Turn the LED off | `sims4-mousectl off` |
| Windows-style “color shift” presets: `aurora`, `ember`, `ocean`, `spectrum` | `sims4-mousectl preset aurora` |
| Cycle your own colours | `sims4-mousectl shift red,orange,yellow` |
| Breathing / fade | `sims4-mousectl breathe cyan --period 2.5` |
| Rainbow hue cycle | `sims4-mousectl rainbow --period 8` |
| Save the current colour to the mouse flash | add `--save`, or `sims4-mousectl save` |
| Show device and firmware version | `sims4-mousectl info` |

The mouse firmware understands a steady colour only. Animations are therefore **host-driven**:
the tool streams colour frames to the LED at 10 frames per second — exactly how SteelSeries Engine
does “color shift” on Windows. Effects run in the foreground until Ctrl-C (or until `--repeat` /
`--duration` is reached); when the process stops, the LED keeps the last colour it showed.

## Supported hardware

* SteelSeries “The Sims 4 Gaming Mouse” — USB ID `1038:1386` (tested firmware: `1.50`)
* Interface 0 of the mouse: vendor HID, usage page `0xFFC0`

Other SteelSeries mice use different command sets; see [rivalcfg](https://github.com/flozz/rivalcfg)
for the Rival/Sensei/Aerox families. This tool never writes DPI, polling rate or button mappings.

## Install

Requirements: Linux with `hidraw` (any current distro) and Python ≥ 3.9 (standard library only).

```sh
git clone https://github.com/purplepalmdash/sims4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # udev rule + symlink in /usr/local/bin (or ~/.local/bin)
sims4-mousectl info
```

`install.sh` does two small things:

1. installs `udev/60-sims4-mouse.rules` into `/etc/udev/rules.d/` (gives the logged-in user
   access to the mouse’s hidraw node through `uaccess`), reloads udev, and
2. symlinks `bin/sims4-mousectl` into `/usr/local/bin` (use `--prefix ~/.local` to avoid sudo
   for the symlink; it falls back to `~/.local` automatically when `/usr/local` is not writable).

Replug the mouse once if it was already connected. To uninstall: `sudo ./install.sh --uninstall`.

**No install wanted?** Everything runs straight from the checkout, either with the udev rule or
with `sudo`:

```sh
./bin/sims4-mousectl --help
sudo ./bin/sims4-mousectl color red
```

Manual alternative to `install.sh`: copy `udev/60-sims4-mouse.rules` to `/etc/udev/rules.d/`,
run `sudo udevadm control --reload-rules && sudo udevadm trigger --subsystem-match=hidraw`, and
optionally symlink `bin/sims4-mousectl` anywhere on your `PATH`.

You need write access to the mouse's vendor hidraw node. If `sims4-mousectl` says
`permission denied`, the udev rule is not active yet (replug / `install.sh`) or run it with `sudo`.

## Usage

```text
sims4-mousectl [--device PATH] [--dry-run] [--quiet] COMMAND ...

info                           device path + firmware version
color COLOR [--save]           steady LED colour
off [--save]                   LED off
preset NAME [--period S]       aurora | ember | ocean | spectrum (color shift, 22 s/loop default)
shift COLOR... [--period S]    cycle two or more colours (4 s/loop default)
breathe COLOR [--period S]     fade in/out (2.4 s/cycle default)
rainbow [--period S]           hue cycle (8 s/cycle default)
save                           store current lighting settings in mouse flash
list                           show presets, named colours and effects
```

Colours can be `#RRGGBB`, `RRGGBB`, `#RGB`, `rgb(r,g,b)` or a name from `sims4-mousectl list`
(`red`, `green`, `blue`, `white`, `orange`, `cyan`, `magenta`, `sims`, `warm-white`, …).

All effects accept:

* `--repeat N` — play N full loops, then stop (default `0` = run until Ctrl-C)
* `--duration SECONDS` — stop after this many seconds (the shorter limit wins)
* `--dry-run` — print the 33-byte HID frames instead of sending them (no device needed; an
  infinite effect simulates one loop and exits)
* `-d PATH` — use a specific `/dev/hidrawN` instead of auto-detecting the mouse
* `-q` — suppress messages

Examples:

```sh
sims4-mousectl color '#19ff00'           # The Sims plumbob green, steady
sims4-mousectl color red --save          # also survives unplug / reboot
sims4-mousectl preset spectrum           # Windows-style rainbow pulse, Ctrl-C to stop
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

If you exit an effect with Ctrl-C the LED keeps the last colour shown, so follow it with
`sims4-mousectl color …` or `off` if you want something else.

### Dry run

`--dry-run` prints every HID frame that would be sent, e.g.

```console
$ sims4-mousectl --dry-run color red
dry-run: 00 07 00 FF 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
dry-run: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
LED set to #ff0000
```

## How it works

* Interface 0 of the mouse is a vendor HID interface. Configuration commands are 32-byte HID
  output reports; on Linux they are written to the hidraw node as report ID `0x00` + 32 bytes.
* `[00 07 00 RR GG BB …]` sets the LED colour. `[00 …]` (all zeros) ends colour streaming and
  commits a steady colour. `[00 09 00 …]` saves to flash, `[00 10 00 …]` reads the firmware version.
* SteelSeries Engine streams colour-shift frames every 100 ms; the built-in presets here follow
  the gradient presets shipped with Engine 3 for this mouse (`aurora`, `ember`, `ocean`, `spectrum`).

The full frame layout, command table and reverse-engineering notes are in
[docs/protocol.md](docs/protocol.md).

## Notes and limitations

* The mouse has a single RGB LED zone; `preset`, `shift`, `breathe` and `rainbow` only look as
  smooth as 10 Hz allows (the engine uses the same 10 Hz step).
* The firmware has no brightness command; `--min-brightness` / `--max-brightness` only scale the
  colour values sent by `breathe`.
* Colours set with `color`/`off` without `--save` are volatile; use `--save` or `sims4-mousectl save`
  to write them to flash (the mouse reports no readback for lighting, so the tool cannot show the
  stored colour).
* Only the lighting commands were needed here. Other commands found in the vendor descriptor
  (DPI, polling rate, reset, button mapping) are documented in `docs/protocol.md` but intentionally
  not exposed.

## Development

```sh
python3 -m unittest discover -s tests -v     # no hardware required
./bin/sims4-mousectl --dry-run list
```

The test suite covers packet construction, colour maths, effects/timing, CLI behaviour and
device discovery (against a fake sysfs tree).

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `permission denied opening /dev/hidrawN` | install the udev rule (`sudo ./install.sh`), replug the mouse, or run with `sudo` |
| `no hidraw node found for 1038:1386` | check `lsusb`; the mouse is not plugged in, or hidraw is unavailable |
| LED does not change | make sure no other process (e.g. a Windows VM) is driving the mouse; try `sims4-mousectl color red`, then `info` |
| Animation stutters | use a longer `--period`; `--interval` of breathe/rainbow can be lowered down to 0.011 s |
| Wrong `/dev/hidrawN` chosen | pass `-d /dev/hidrawN` explicitly |

## Disclaimer

This is an unofficial community project, not affiliated with or endorsed by SteelSeries or EA.
“SteelSeries” and “The Sims 4” are trademarks of their respective owners. No vendor binaries or
firmware files are included or redistributed.

## License

[MIT](LICENSE)

> AI生成
