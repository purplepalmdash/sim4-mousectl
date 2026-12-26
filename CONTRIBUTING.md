# Contributing

Thanks for taking a look at sims4-mousectl!

## Quick start

```sh
git clone https://github.com/purplepalmdash/sims4-mousectl.git
cd sims4-mousectl
python3 -m unittest discover -s tests -v
./bin/sims4-mousectl --dry-run color red
```

No hardware is needed for the unit tests or `--dry-run`.

## Reporting issues

Please include:

* output of `sims4-mousectl info` (and `lsusb -d 1038:1386 -v`);
* the command you ran and the complete output;
* whether you tested with the udev rule installed or with `sudo`.

If a lighting effect looks wrong on your mouse, a short video or a description of what you see
versus what you expected helps a lot — the protocol notes in `docs/protocol.md` list which parts
were verified on real hardware.

## Pull requests

* Keep the standard-library-only constraint (no third-party Python packages).
* Add or update tests for behaviour changes (`tests/`).
* Run `python3 -m unittest discover -s tests -v` before pushing.
* Update `docs/protocol.md` when you learn something new about the device protocol.
* Use Conventional Commit messages (`feat:`, `fix:`, `docs:`, `ci:`, …).

## Scope

This tool is intentionally limited to the lighting of the SteelSeries “The Sims 4 Gaming Mouse”
(1038:1386). Other SteelSeries mice use different protocols; please contribute those to
[rivalcfg](https://github.com/flozz/rivalcfg) or the respective project instead.

By contributing you agree that your contributions are licensed under the MIT License.

> AI生成
