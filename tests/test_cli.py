import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from sims4_mousectl import cli, colors, device, effects, protocol


class CliTests(unittest.TestCase):
    def run_cli(self, *argv):
        transport = device.DryRunTransport()
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(cli, "_open_transport", return_value=transport):
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["--dry-run", *argv])
        return code, out.getvalue(), err.getvalue(), transport.frames

    # ------------------------------------------------------------------ static

    def test_color_red(self):
        code, out, err, frames = self.run_cli("color", "red")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(frames, [protocol.led_color_frame((255, 0, 0)), protocol.stop_sequence_frame()])
        self.assertIn("LED set to #ff0000", out)

    def test_color_hex_with_save(self):
        code, _, _, frames = self.run_cli("color", "#19ff00", "--save")
        self.assertEqual(code, 0)
        self.assertEqual(frames, [
            protocol.led_color_frame((0x19, 0xFF, 0x00)),
            protocol.stop_sequence_frame(),
            protocol.save_frame(),
        ])

    def test_color_quiet(self):
        code, out, err, frames = self.run_cli("--quiet", "color", "blue")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertEqual(err, "")
        self.assertEqual(frames[0], protocol.led_color_frame((0, 0, 255)))

    def test_off(self):
        code, out, _, frames = self.run_cli("off")
        self.assertEqual(code, 0)
        self.assertEqual(frames[0], protocol.led_color_frame((0, 0, 0)))
        self.assertEqual(frames[-1], protocol.stop_sequence_frame())
        self.assertIn("LED off", out)

    def test_invalid_color(self):
        code, _, err, frames = self.run_cli("color", "not-a-color")
        self.assertEqual(code, 1)
        self.assertEqual(frames, [])
        self.assertIn("unrecognized color", err)

    # ------------------------------------------------------------------ info / save / list

    def test_info_dry_run(self):
        code, out, _, frames = self.run_cli("info")
        self.assertEqual(code, 0)
        self.assertEqual(frames, [protocol.firmware_query_frame()])
        self.assertIn("SteelSeries The Sims 4 Gaming Mouse", out)
        self.assertIn("1038:1386", out)
        self.assertIn("no reply", out)

    def test_save(self):
        code, out, _, frames = self.run_cli("save")
        self.assertEqual(code, 0)
        self.assertEqual(frames, [protocol.save_frame()])
        self.assertIn("saved", out.lower())

    def test_list(self):
        code, out, _, frames = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(frames, [])
        for word in ("aurora", "ember", "ocean", "spectrum", "breathe", "rainbow", "sims"):
            self.assertIn(word, out)

    # ------------------------------------------------------------------ effects

    def test_preset_ember_one_loop(self):
        code, out, _, frames = self.run_cli("preset", "ember", "--period", "1", "--repeat", "1")
        self.assertEqual(code, 0)
        # 1 s at 0.1 s steps -> 10 color frames, then the stop frame
        self.assertEqual(len(frames), 11)
        self.assertEqual(frames[0], protocol.led_color_frame((255, 77, 0)))
        self.assertEqual(frames[5], protocol.led_color_frame((255, 234, 0)))
        self.assertEqual(frames[-1], protocol.stop_sequence_frame())
        self.assertIn("Finished: preset ember", out)

    def test_preset_default_period_simulates_one_loop_in_dry_run(self):
        # dry-run with no repeat/duration must not hang; it plays one 22 s loop at 100 ms
        code, out, _, frames = self.run_cli("-q", "preset", "aurora")
        self.assertEqual(code, 0)
        self.assertEqual(len(frames), 220 + 1)
        self.assertEqual(frames[0], protocol.led_color_frame((255, 0, 225)))
        self.assertEqual(frames[-1], protocol.stop_sequence_frame())
        self.assertEqual(out, "")

    def test_preset_duration_caps_run(self):
        code, _, _, frames = self.run_cli("preset", "ember", "--period", "1", "--duration", "0.45")
        self.assertEqual(code, 0)
        self.assertEqual(len(frames), 5 + 1)  # t = 0, .1, .2, .3, .4 + stop
        self.assertEqual(frames[-1], protocol.stop_sequence_frame())

    def test_preset_repeat_and_duration_shorter_wins(self):
        _, _, _, frames = self.run_cli("preset", "ember", "--period", "1", "--repeat", "2", "--duration", "0.25")
        self.assertEqual(len(frames), 3 + 1)

    def test_shift(self):
        code, _, _, frames = self.run_cli("shift", "red,blue", "--period", "1", "--repeat", "1")
        self.assertEqual(code, 0)
        self.assertEqual(len(frames), 10 + 1)
        self.assertEqual(frames[0], protocol.led_color_frame((255, 0, 0)))
        self.assertEqual(frames[5], protocol.led_color_frame((0, 0, 255)))
        self.assertEqual(frames[-1], protocol.stop_sequence_frame())

    def test_shift_needs_two_colors(self):
        code, _, err, frames = self.run_cli("shift", "red", "--period", "1")
        self.assertEqual(code, 1)
        self.assertEqual(frames, [])
        self.assertIn("at least two colors", err)

    def test_breathe_frames(self):
        code, _, _, frames = self.run_cli("breathe", "red", "--period", "1", "--repeat", "1", "--interval", "0.1")
        self.assertEqual(code, 0)
        self.assertEqual(len(frames), 10 + 1)
        self.assertEqual(frames[0], protocol.led_color_frame((20, 0, 0)))   # minimum 0.08 * 255
        self.assertEqual(frames[5], protocol.led_color_frame((255, 0, 0)))  # halfway = brightest
        self.assertEqual(frames[-1], protocol.stop_sequence_frame())

    def test_breathe_custom_bounds(self):
        _, _, _, frames = self.run_cli("breathe", "ffffff", "--period", "1", "--interval", "0.25",
                                       "--min-brightness", "0", "--max-brightness", "1", "--repeat", "1")
        self.assertEqual(len(frames), 4 + 1)
        self.assertEqual(frames[0], protocol.led_color_frame((0, 0, 0)))
        self.assertEqual(frames[2], protocol.led_color_frame((255, 255, 255)))

    def test_rainbow(self):
        code, _, _, frames = self.run_cli("rainbow", "--period", "1", "--repeat", "1", "--interval", "0.1")
        self.assertEqual(code, 0)
        self.assertEqual(len(frames), 10 + 1)
        self.assertEqual(frames[0], protocol.led_color_frame((255, 0, 0)))
        self.assertEqual(frames[-1], protocol.stop_sequence_frame())

    def test_non_positive_options_rejected(self):
        for argv in (
            ("breathe", "red", "--period", "0"),
            ("breathe", "red", "--interval", "0", "--repeat", "1"),
            ("shift", "red,blue", "--period", "-1"),
            ("rainbow", "--duration", "-2"),
        ):
            with self.subTest(argv=argv):
                code, _, err, _ = self.run_cli(*argv)
                self.assertEqual(code, 1)
                self.assertIn("error", err)

    def test_unknown_preset_is_usage_error(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                self.run_cli("preset", "no-such-preset")
        self.assertEqual(ctx.exception.code, 2)

    def test_dry_run_without_transport_patch(self):
        # ensure the built-in dry-run transport path itself works
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["--dry-run", "--quiet", "preset", "ember", "--period", "0.3", "--repeat", "1"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()