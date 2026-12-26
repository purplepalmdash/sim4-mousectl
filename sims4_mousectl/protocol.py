"""Wire protocol of the SteelSeries "The Sims 4 Gaming Mouse" (USB 1038:1386).

The mouse exposes three HID interfaces.  Interface 0 is vendor specific
(usage page 0xFFC0, usage 0x0001) and carries configuration commands as
fixed 32-byte HID output reports.  On Linux, hidraw expects the report ID
(always 0x00) in front of the report, so every write is a 33-byte frame:

    byte 0       report ID (0x00)
    byte 1       command
    byte 2       selector / argument
    byte 3..31   parameters, zero padded

Frames used for lighting:

    [00 07 00 rr gg bb 00 ...]   LED color.  A single frame sets a steady
                                 color; streaming these frames every ~100 ms
                                 produces the Windows "color shift" effect.
    [00 00 ... 00] (33 zeros)    Stop/reset the sequence.  Sent right after
                                 a steady color frame it commits that color
                                 and returns the LED to static mode.
    [00 09 00 00 ...]            Save current settings to flash.
    [00 10 00 00 ...]            Firmware query; the device answers with two
                                 bytes [minor_bcd, major] on the interrupt-IN
                                 endpoint (0x50 0x01 -> version 1.50).

The layout above was derived from the device specification files shipped
with SteelSeries Engine 3 (3.3.3, 3.4.0 and 3.12.0) and verified on a
1038:1386 mouse with firmware 1.50.  See docs/protocol.md for details.
"""

from __future__ import annotations

from typing import Optional, Tuple

VENDOR_ID = 0x1038
PRODUCT_ID = 0x1386
PRODUCT_NAME = "SteelSeries The Sims 4 Gaming Mouse"

VENDOR_USAGE_PAGE = 0xFFC0
REPORT_ID = 0x00
PAYLOAD_SIZE = 32
FRAME_SIZE = PAYLOAD_SIZE + 1  # report ID + report

#: Delay the firmware expects between two HID commands (10 ms in the
#: vendor descriptor).  A little margin is added by callers.
COMMAND_DELAY = 0.010

#: Interval at which SteelSeries Engine streams color-shift frames.
SEQUENCE_STEP_INTERVAL = 0.100

CMD_RESET = 0x01
CMD_RESOLUTION = 0x03
CMD_POLLING_RATE = 0x04
CMD_LED_COLOR = 0x07
CMD_SAVE = 0x09
CMD_FIRMWARE = 0x10

#: DPI value -> level byte of the `03 00 level` command (Engine UI mapping).
DPI_LEVELS = {1600: 0x01, 1200: 0x02, 800: 0x03, 400: 0x04}
#: Polling rate (Hz) -> level byte of the `04 00 level` command.  The mouse is a
#: full-speed HID device (endpoint interval 2 ms), so 1000 Hz is not offered.
POLLING_LEVELS = {500: 0x02, 250: 0x03, 125: 0x04}

RGB = Tuple[int, int, int]


def _clamp_byte(value: int) -> int:
    return max(0, min(255, int(value)))


def make_frame(payload: bytes) -> bytes:
    """Wrap a 32-byte report payload into a hidraw frame (report ID + payload)."""
    if len(payload) > PAYLOAD_SIZE:
        raise ValueError(f"payload too long: {len(payload)} > {PAYLOAD_SIZE}")
    return bytes([REPORT_ID]) + bytes(payload).ljust(PAYLOAD_SIZE, b"\x00")


def led_color_frame(rgb: RGB) -> bytes:
    """Frame that sets the LED color (0x07 0x00 R G B)."""
    r, g, b = (_clamp_byte(c) for c in rgb)
    return make_frame(bytes([CMD_LED_COLOR, 0x00, r, g, b]))


def stop_sequence_frame() -> bytes:
    """All-zero frame: ends color streaming and commits the last steady color."""
    return make_frame(bytes(PAYLOAD_SIZE))


def save_frame() -> bytes:
    """Frame that stores the current lighting settings in the mouse flash."""
    return make_frame(bytes([CMD_SAVE, 0x00]))


def resolution_frame(dpi: int) -> bytes:
    """Frame that selects one of the four CPI presets (400/800/1200/1600 DPI)."""
    try:
        level = DPI_LEVELS[dpi]
    except KeyError:
        raise ValueError(f"unsupported DPI {dpi!r}; choose one of {sorted(DPI_LEVELS)}") from None
    return make_frame(bytes([CMD_RESOLUTION, 0x00, level]))


def polling_rate_frame(hz: int) -> bytes:
    """Frame that selects the polling rate (125/250/500 Hz)."""
    try:
        level = POLLING_LEVELS[hz]
    except KeyError:
        raise ValueError(f"unsupported polling rate {hz!r}; choose one of {sorted(POLLING_LEVELS)}") from None
    return make_frame(bytes([CMD_POLLING_RATE, 0x00, level]))


def firmware_query_frame() -> bytes:
    return make_frame(bytes([CMD_FIRMWARE, 0x00]))


def parse_firmware(response: Optional[bytes]) -> Optional[str]:
    """Decode the two-byte firmware reply ([minor BCD, major]) into "1.50"."""
    if not response or len(response) < 2:
        return None
    minor, major = response[0], response[1]
    return f"{major}.{minor:02x}"