"""Command line interface for sims4-mousectl."""

from __future__ import annotations

import argparse
import sys
import time
from typing import List, Optional

from . import __version__, colors, device, effects, protocol

PROG = "sims4-mousectl"


class CliError(Exception):
    """User-facing command line error."""


def _add_run_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--repeat",
        type=int,
        default=0,
        metavar="N",
        help="stop after N full loops (default: 0, run until Ctrl-C)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=None,
        metavar="SECONDS",
        help="stop after this many seconds (overrides the loop count if shorter)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description=(
            "Control the RGB lighting of the SteelSeries 'The Sims 4 Gaming Mouse' (1038:1386) "
            "on Linux: steady colors and host-driven lighting effects."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  sims4-mousectl color red\n"
            "  sims4-mousectl color '#19ff00' --save\n"
            "  sims4-mousectl preset aurora\n"
            "  sims4-mousectl shift red,orange,yellow --period 4\n"
            "  sims4-mousectl breathe cyan --period 2.5\n"
            "  sims4-mousectl rainbow --period 8\n"
            "  sims4-mousectl off\n"
            "  sims4-mousectl info\n"
            "  sims4-mousectl gui            # graphical panel in the browser (or: sims4-mouse-panel)\n"
        ),
    )
    parser.add_argument("-d", "--device", metavar="PATH", help="hidraw node (default: auto-detect)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the 33-byte HID frames instead of sending them (effects simulate one loop)",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="suppress informational output")
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")

    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p = sub.add_parser("info", help="show device path and firmware version")
    p.set_defaults(func=cmd_info)

    p = sub.add_parser("gui", help="open the graphical configuration panel in your browser")
    p.add_argument("--port", type=int, default=0, help="localhost port (default: pick a free port)")
    p.add_argument("--no-browser", action="store_true", help="do not open a browser automatically")
    p.add_argument("--tray", action="store_true",
                   help="run as a resident system-tray icon instead of only a browser panel")
    p.add_argument("--open", action="store_true", help="with --tray: open the panel in the browser on startup")
    p.add_argument("--lang", choices=["en", "zh-CN", "zh-TW", "ja"], metavar="CODE",
                   help="interface language: en, zh-CN, zh-TW or ja (default: system/browser locale)")
    p.set_defaults(func=cmd_gui)

    p = sub.add_parser("color", help="set a steady LED color")
    p.add_argument("color", help="RRGGBB, #RRGGBB, rgb(r,g,b) or a color name")
    p.add_argument("--save", action="store_true", help="also save the color to the mouse flash")
    p.set_defaults(func=cmd_color)

    p = sub.add_parser("off", help="turn the LED off")
    p.add_argument("--save", action="store_true", help="also save the off state to the mouse flash")
    p.set_defaults(func=cmd_off)

    p = sub.add_parser("preset", help="play a Windows-style color-shift preset")
    p.add_argument("name", choices=sorted(effects.PRESETS), metavar="NAME",
                   help="one of: " + ", ".join(sorted(effects.PRESETS)))
    p.add_argument("--period", type=float, default=None, metavar="SECONDS",
                   help="seconds per loop (default: 22 s, like SteelSeries Engine)")
    _add_run_options(p)
    p.set_defaults(func=cmd_preset)

    p = sub.add_parser("shift", help="cycle through two or more colors")
    p.add_argument("colors", nargs="+", metavar="COLOR",
                   help="two or more colors, e.g. red,orange,yellow")
    p.add_argument("--period", type=float, default=4.0, metavar="SECONDS", help="seconds per loop")
    _add_run_options(p)
    p.set_defaults(func=cmd_shift)

    p = sub.add_parser("breathe", help="fade a color in and out")
    p.add_argument("color", help="color to breathe")
    p.add_argument("--period", type=float, default=2.4, metavar="SECONDS",
                   help="seconds for one full dim/bright cycle")
    p.add_argument("--min-brightness", type=float, default=0.08, metavar="F",
                   help="dimmest level, 0..1 (default: 0.08; avoids a full blackout)")
    p.add_argument("--max-brightness", type=float, default=1.0, metavar="F",
                   help="brightest level, 0..1 (default: 1.0)")
    p.add_argument("--interval", type=float, default=0.05, metavar="SECONDS",
                   help="frame interval (default: 0.05)")
    _add_run_options(p)
    p.set_defaults(func=cmd_breathe)

    p = sub.add_parser("rainbow", help="cycle smoothly through all hues")
    p.add_argument("--period", type=float, default=8.0, metavar="SECONDS", help="seconds per full hue cycle")
    p.add_argument("--saturation", type=float, default=1.0, metavar="F", help="0..1 (default: 1.0)")
    p.add_argument("--value", type=float, default=1.0, metavar="F", help="brightness 0..1 (default: 1.0)")
    p.add_argument("--interval", type=float, default=0.1, metavar="SECONDS",
                   help="frame interval (default: 0.1)")
    _add_run_options(p)
    p.set_defaults(func=cmd_rainbow)

    p = sub.add_parser("save", help="store the current lighting settings in the mouse flash")
    p.set_defaults(func=cmd_save)

    p = sub.add_parser("list", help="list presets, named colors and effect commands")
    p.set_defaults(func=cmd_list)

    return parser


# --------------------------------------------------------------------------- helpers


def _open_transport(args: argparse.Namespace) -> device.HidrawTransport | device.DryRunTransport:
    if args.dry_run:
        return device.DryRunTransport().open()
    path = args.device or device.find_device()
    return device.HidrawTransport(path).open()


def _write(transport, frame: bytes, args: argparse.Namespace, delay: float = protocol.COMMAND_DELAY) -> None:
    transport.write(frame)
    if args.dry_run:
        if not args.quiet:
            print("dry-run: " + frame.hex(" ").upper())
    elif delay > 0:
        time.sleep(delay)


def _send_static(transport, rgb, args: argparse.Namespace, save: bool = False) -> None:
    """Steady color = color frame followed by the all-zero stop frame."""
    _write(transport, protocol.led_color_frame(rgb), args)
    _write(transport, protocol.stop_sequence_frame(), args)
    if save:
        _write(transport, protocol.save_frame(), args)


def _parse_rgb(text: str):
    return colors.parse_color(text)


def _validate_interval(interval: float) -> float:
    if interval <= 0:
        raise CliError("--interval must be > 0")
    return effects.clamp_interval(interval)


# --------------------------------------------------------------------------- commands


def cmd_info(args: argparse.Namespace) -> int:
    with _open_transport(args) as transport:
        path = getattr(transport, "path", "(dry-run)")
        _write(transport, protocol.firmware_query_frame(), args, delay=0)
        response = transport.read(0.5)
    firmware = protocol.parse_firmware(response)
    print(f"device:   {path}")
    print(f"model:    {protocol.PRODUCT_NAME} ({protocol.VENDOR_ID:04x}:{protocol.PRODUCT_ID:04x})")
    print(f"firmware: {firmware if firmware else 'no reply (dry-run or unsupported)'}")
    return 0


def cmd_gui(args: argparse.Namespace) -> int:
    """Start the local web configuration panel (same as sims4-mouse-panel)."""
    from .panel.launcher import main as panel_main

    argv: List[str] = []
    if args.dry_run:
        argv.append("--dry-run")
    if args.no_browser:
        argv.append("--no-browser")
    if args.tray:
        argv.append("--tray")
    if args.open:
        argv.append("--open")
    if getattr(args, "lang", None):
        argv += ["--lang", args.lang]
    if args.port:
        argv += ["--port", str(args.port)]
    return panel_main(argv)


def cmd_color(args: argparse.Namespace) -> int:
    rgb = _parse_rgb(args.color)
    with _open_transport(args) as transport:
        _send_static(transport, rgb, args, save=args.save)
    if not args.quiet:
        print(f"LED set to {colors.format_color(rgb)}" + (" (saved)" if args.save else ""))
    return 0


def cmd_off(args: argparse.Namespace) -> int:
    with _open_transport(args) as transport:
        _send_static(transport, (0, 0, 0), args, save=args.save)
    if not args.quiet:
        print("LED off" + (" (saved)" if args.save else ""))
    return 0


def _run_effect(args, effect_fn, period: float, interval: float, label: str) -> int:
    interval = _validate_interval(interval)
    if period <= 0:
        raise CliError("--period must be > 0")
    total_time = effects.plan_total_time(period, args.repeat, args.duration)
    if args.dry_run and total_time is None:
        total_time = period  # simulate exactly one loop, no sleeping
    if total_time is not None and total_time <= 0:
        raise CliError("nothing to play (duration/repeat is zero)")

    with _open_transport(args) as transport:
        try:
            if total_time is not None:
                start = time.monotonic()
                for index, _t, rgb in effects.iter_effect(effect_fn, interval, total_time):
                    transport.write(protocol.led_color_frame(rgb))
                    if args.dry_run:
                        if not args.quiet:
                            print(
                                f"dry-run: [{index:04d}] rgb({rgb[0]:3d},{rgb[1]:3d},{rgb[2]:3d}) "
                                + protocol.led_color_frame(rgb).hex(" ").upper()
                            )
                    else:
                        wait = start + (index + 1) * interval - time.monotonic()
                        if wait > 0:
                            time.sleep(wait)
                _write(transport, protocol.stop_sequence_frame(), args)
            else:
                start = time.monotonic()
                index = 0
                while True:
                    rgb = effect_fn(index * interval)
                    transport.write(protocol.led_color_frame(rgb))
                    index += 1
                    wait = start + index * interval - time.monotonic()
                    if wait > 0:
                        time.sleep(wait)
        except KeyboardInterrupt:
            _write(transport, protocol.stop_sequence_frame(), args)
            if not args.quiet:
                print("\nStopped; the LED keeps the last color shown.", file=sys.stderr)
            return 130
    if not args.quiet:
        print(f"Finished: {label}" + (" (dry-run)" if args.dry_run else ""))
    return 0


def cmd_preset(args: argparse.Namespace) -> int:
    preset = effects.PRESETS[args.name]
    period = args.period if args.period is not None else preset["period"]
    effect = effects.make_preset(args.name, period=period)
    return _run_effect(args, effect, period, effects.DEFAULT_INTERVAL, f"preset {args.name}")


def cmd_shift(args: argparse.Namespace) -> int:
    stops: List = list(colors.parse_color_list(args.colors))
    effect = effects.make_shift(stops, period=args.period)
    return _run_effect(args, effect, args.period, effects.DEFAULT_INTERVAL,
                       "color shift " + " -> ".join(colors.format_color(c) for c in stops))


def cmd_breathe(args: argparse.Namespace) -> int:
    rgb = _parse_rgb(args.color)
    effect = effects.make_breathe(rgb, period=args.period,
                                  minimum=args.min_brightness, maximum=args.max_brightness)
    return _run_effect(args, effect, args.period, args.interval, f"breathe {colors.format_color(rgb)}")


def cmd_rainbow(args: argparse.Namespace) -> int:
    effect = effects.make_rainbow(period=args.period, saturation=args.saturation, value=args.value)
    return _run_effect(args, effect, args.period, args.interval, "rainbow")


def cmd_save(args: argparse.Namespace) -> int:
    with _open_transport(args) as transport:
        _write(transport, protocol.save_frame(), args)
    if not args.quiet:
        print("Lighting settings saved to device flash")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    print("Presets (sims4-mousectl preset NAME):")
    for name in sorted(effects.PRESETS):
        p = effects.PRESETS[name]
        print(f"  {name:<9} {p['summary']}  [{p['period']:.0f} s per loop]")
    print("\nEffects:")
    print("  color COLOR            steady color")
    print("  shift C1,C2,...        cycle your own colors")
    print("  breathe COLOR          fade in/out")
    print("  rainbow                hue cycle")
    print("  off                    turn the LED off")
    print("\nNamed colors:")
    names = sorted(colors.NAMED_COLORS)
    for i in range(0, len(names), 8):
        print("  " + "  ".join(f"{n:<10}" for n in names[i:i + 8]).rstrip())
    print("\nAny #RRGGBB hex value or rgb(r,g,b) also works.")
    return 0


# --------------------------------------------------------------------------- entry point


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except KeyboardInterrupt:
        return 130
    except (CliError, colors.ColorError, device.MouseError, ValueError) as exc:
        print(f"{PROG}: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())