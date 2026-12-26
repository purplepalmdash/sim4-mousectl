# Protocol notes: SteelSeries “The Sims 4 Gaming Mouse” (1038:1386)

These notes document the lighting protocol that `sims4-mousectl` implements, plus the commands
found in the vendor’s device specification that the tool does **not** expose.  Everything here was
derived by analysing the official SteelSeries Engine 3 device specification files (versions 3.3.3,
3.4.0 and 3.12.0) and by testing on a real 1038:1386 mouse with firmware 1.50.  No vendor binaries,
firmware images or specification files are redistributed in this repository.

## USB layout

`lsusb -d 1038:1386 -v` shows three HID interfaces:

| Interface | Report descriptor | Role |
| --- | --- | --- |
| 0 | 32-byte IN + 32-byte OUT on usage page `0xFFC0`, feature report | vendor configuration interface |
| 1 | boot mouse | pointer input |
| 2 | boot keyboard | media/extra keys |

Configuration commands go to **interface 0** only.  Its output report has no report ID in the
descriptor; on Linux, hidraw always expects a leading report-ID byte, so a command is written as a
33-byte buffer:

```
byte 0        report ID = 0x00
byte 1        command
byte 2        selector / argument
byte 3..31    parameters, zero padded (32-byte report)
```

The kernel sends this to the device as a HID `SET_REPORT` control transfer with the leading zero
report ID stripped (32 bytes on the wire).  Replies arrive on interrupt-IN endpoint `0x81`.

Commands are spaced at least 10 ms apart (the vendor descriptor defines
`time-between-commands = 10`).

## Lighting commands

| Frame (report ID stripped) | Meaning |
| --- | --- |
| `07 00 RR GG BB 00 …` | LED colour.  Sets the single RGB zone immediately.  Also used frame-by-frame for animations. |
| `00 00 … 00` (32 zero bytes after the report ID, i.e. a 33-byte all-zero frame) | End of stream / stop.  After a steady colour frame this commits the colour and returns the LED to static mode. |
| `09 00 00 …` | Save current settings to flash. |
| `10 00 00 …` | Firmware query.  The device answers with two bytes on the interrupt-IN endpoint: `[minor BCD, major]`.  `50 01` → version `1.50`. |

### Steady colour

SteelSeries Engine’s `write_all_illumination` API performs exactly two writes:

1. `07 00 RR GG BB …` — the colour,
2. a 33-byte frame that is all zeros — stops any running color sequence.

`sims4-mousectl color` reproduces this pair.  `off` is the same flow with `00 00 00`.

The all-zero frame matters: after the device has seen a partial sequence it can ignore colour
frames until it receives this frame.  Sending it after every steady colour keeps the tool reliable.

### Color shift (animated gradients)

The vendor descriptor defines the colour sequence as a template

```
report_id=00  command=07  selector=00  red=00  green=00  blue=00
```

with rewrite instructions `((11 0) (12 1) (13 2))`: for every colour tuple `[R, G, B]` from the
sequence data, byte 11 gets R, byte 12 gets G, byte 13 gets B.  The instruction offsets 11–13 match
the RGB fields once the 8-byte device-chunk header used inside the Engine is included; after the
Engine’s HID handler strips the chunk header, **each animation step is simply the same
`07 00 RR GG BB` frame as a steady colour**.

Timing comes from the Engine’s Windows sequencer, which calls `Sleep(100)` between steps, i.e.
10 frames per second.  It loops the sequence `repeat` times.  The default `repeat` stored for this
mouse is 255.

The Engine database for this mouse contains four built-in color-shift presets
(the `color_sequences` table).  `sims4-mousectl preset` recreates the same gradients with
procedurally generated frames:

| Preset | Gradient stops |
| --- | --- |
| `aurora` | `(255,0,225)` → `(255,234,0)` → `(0,204,255)` → back to magenta |
| `ember` | `(255,77,0)` ↔ `(255,234,0)` |
| `ocean` | `(59,209,255)` → `(140,0,255)` → `(0,204,255)` → back to sky blue |
| `spectrum` | black → red → black → yellow → black → green → black → cyan → black → blue → black → magenta → black |

`sims4-mousectl` samples gradients at 10 Hz (default 22 s per loop for presets) and stops the
stream with the all-zero frame.  `breathe` and `rainbow` are host-side additions built on the same
colour frame; `breathe` runs at 20 Hz by default, `rainbow` at 10 Hz.

## Additional commands (exposed through the panel)

The same Engine 3 specification defines the sensor settings used by the graphical panel:

| Frame | Meaning | Status |
| --- | --- | --- |
| `04 00 LL …` | polling rate, `LL` = 1 (1000 Hz, unused), 2 (500 Hz), 3 (250 Hz), 4 (125 Hz).  The full-speed mouse endpoint has `bInterval = 2` ms, so only 125/250/500 are offered. | descriptor-derived; 125 Hz measured at 124.4 Hz |
| `03 00 LL …` | resolution preset 1, `LL` = 1 (1600 DPI), 2 (1200), 3 (800), 4 (400) per the Engine UI mapping (`static_resolution_values [4,3,2,1]` ↔ `display [400,800,1200,1600]`, default level 1 ↔ 1600). | descriptor-derived; not independently measured |
| `01 00 00 …` | `reset`.  On the test mouse this re-enumerated the device on the USB bus (firmware reset) and left the LED off until a fresh `07 00` colour frame plus the all-zero frame was sent; the tool never sends it. | avoided |
| `09 00 00 …` | `save_to_flash` (CLI `save` / panel SAVE) | verified |

Both setting frames are sent as a single 33-byte frame without a trailing stop frame, matching
Engine's descriptor.  Button and wheel mappings are declared as dummy structs in the descriptor;
the Engine treats this mouse’s button/wheel remapping as driver-only, so no HID command is defined
for them.

## Verification log

Checked on 2026-12-26 against a 1038:1386 mouse (firmware `1.50`, USB bus 3):

* `info` → firmware reply `50 01` → `1.50`.
* Steady colour frames `07 00 FF 00 00 …` followed by the all-zero frame produce a solid red LED;
  `07 00 00 FF 00 …` produces green; black turns the LED off (checked visually by the owner).
* Failure modes found while probing (worth knowing when debugging):
  * Sending a colour frame with `RR=GG=BB=0` in the fields turns the LED off; if the device was
    left after an aborted sequence, follow with the all-zero frame and a fresh colour frame.
  * Sending `08 01 …` or `07 01 …` (Rival / Sensei-style commands) does not set the colour; the
    device went dark until a proper `07 00` colour frame plus the all-zero frame was sent.
* `usbmon` (`/sys/kernel/debug/usb/usbmon/3u`) shows each 33-byte hidraw write leaving as a single
  `SET_REPORT` control transfer carrying 32 bytes `07 00 RR GG BB 00 …`; a `preset ember` run
  emits one colour frame every 100 ms followed by the 32-zero-byte stop frame.
* Unit tests (`python3 -m unittest discover -s tests`) cover frame construction, gradient maths,
  timing, CLI behaviour and hidraw socket discovery without hardware.
* Visual check: the owner watched a 27-second demo (`rainbow` 6 s, `breathe cyan` 4 s,
  `preset spectrum` 4 s, `preset aurora` 8 s, `shift red,green,blue` 3 s, then steady red) and
  confirmed every effect looked as described and that the LED ended red steady.
* Flash persistence: `color '#19ff00' --save` followed by unplugging and replugging the mouse
  brought the LED back in green steady; the red default was saved back afterwards.
* Graphical panel backend (`scripts/hw_verify.py`, HTTP API + `usbmon`): Color Shift preset
  `spectrum` streamed 14 `07 00 RR GG BB` frames in 1.30 s with 100.0 ms spacing (100.2 ms first
  delta, ≤ 0.2 ms jitter), starting at black then ramping `0x0e, 0x1c, 0x2a …`; switching to steady
  blue sent `07 00 33 66 ff` followed by the 32-zero-byte frame; SAVE sent colour/stop/CPI/polling
  frames and the `09 00` flash-save frame; the mouse was left steady red and saved.
* Polling-rate measurement: 125 Hz setting produced 323 input-report completions over 2.588 s
  = 124.4 Hz (usbmon, moving mouse).  A 500 Hz window showed 279.5 Hz because movement gaps made
  the device skip reports (a following capture showed completions at 2 ms multiples); the owner
  asked to defer further measurements, so 250/500 Hz and the CPI levels remain descriptor-derived.
* Reset remains deliberately unused; `scripts/hw_verify.py` and `scripts/ui_smoke.py` automate the
  panel-level regression checks (11 and 30 checks respectively).

> AI生成
