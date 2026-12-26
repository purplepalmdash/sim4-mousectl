import math
import unittest

from sims4_mousectl import effects


class GradientTests(unittest.TestCase):
    def test_cyclic_gradient_aurora(self):
        stops = effects.PRESETS["aurora"]["stops"]
        self.assertEqual(effects.gradient_at(stops, 0.0), (255, 0, 225))
        self.assertEqual(effects.gradient_at(stops, 1 / 3), (255, 234, 0))
        self.assertEqual(effects.gradient_at(stops, 2 / 3), (0, 204, 255))
        self.assertEqual(effects.gradient_at(stops, 1.0), (255, 0, 225))
        self.assertEqual(effects.gradient_at(stops, -1 / 3), (0, 204, 255))

    def test_closed_gradient_spectrum(self):
        stops = effects.PRESETS["spectrum"]["stops"]
        self.assertTrue(effects._closed(stops))
        self.assertEqual(effects.gradient_at(stops, 0.0), (0, 0, 0))
        self.assertEqual(effects.gradient_at(stops, 1 / 12), (255, 0, 0))
        self.assertEqual(effects.gradient_at(stops, 11 / 12), (255, 0, 255))
        self.assertEqual(effects.gradient_at(stops, 1.0), (0, 0, 0))

    def test_two_stops_alternate(self):
        stops = [(0, 0, 0), (255, 255, 255)]
        self.assertEqual(effects.gradient_at(stops, 0.0), (0, 0, 0))
        self.assertEqual(effects.gradient_at(stops, 0.25), (128, 128, 128))
        self.assertEqual(effects.gradient_at(stops, 0.5), (255, 255, 255))
        self.assertEqual(effects.gradient_at(stops, 0.75), (128, 128, 128))

    def test_single_stop(self):
        self.assertEqual(effects.gradient_at([(1, 2, 3)], 0.7), (1, 2, 3))

    def test_presets_are_well_formed(self):
        for name, preset in effects.PRESETS.items():
            with self.subTest(name=name):
                self.assertGreaterEqual(len(preset["stops"]), 2)
                self.assertGreater(preset["period"], 0)
                for color in preset["stops"]:
                    self.assertEqual(len(color), 3)
                    for channel in color:
                        self.assertTrue(0 <= channel <= 255)


class EffectTests(unittest.TestCase):
    def test_steady(self):
        effect = effects.make_steady((10, 20, 30))
        self.assertEqual(effect(0.0), (10, 20, 30))
        self.assertEqual(effect(123.4), (10, 20, 30))

    def test_breathe(self):
        effect = effects.make_breathe((255, 0, 0), period=2.0, minimum=0.08, maximum=1.0)
        self.assertEqual(effect(0.0), (20, 0, 0))       # dimmest at t=0
        self.assertEqual(effect(1.0), (255, 0, 0))      # brightest at half period
        self.assertEqual(effect(2.0), (20, 0, 0))       # back to dimmest after one period
        self.assertEqual(effect(2.5), (138, 0, 0))      # halfway on the way up

    def test_breathe_full_off(self):
        effect = effects.make_breathe((255, 255, 255), period=2.0, minimum=0.0, maximum=1.0)
        self.assertEqual(effect(0.0), (0, 0, 0))
        self.assertEqual(effect(0.5), (127, 127, 127))

    def test_rainbow(self):
        effect = effects.make_rainbow(period=3.0)
        self.assertEqual(effect(0.0), (255, 0, 0))
        self.assertEqual(effect(1.0), (0, 255, 0))
        self.assertEqual(effect(2.0), (0, 0, 255))
        self.assertEqual(effect(3.0), (255, 0, 0))

    def test_rainbow_value_and_saturation(self):
        effect = effects.make_rainbow(period=1.0, saturation=0.0, value=0.5)
        self.assertEqual(effect(0.3), (128, 128, 128))

    def test_shift(self):
        effect = effects.make_shift([(255, 0, 0), (0, 0, 255)], period=2.0)
        self.assertEqual(effect(0.0), (255, 0, 0))
        self.assertEqual(effect(1.0), (0, 0, 255))
        self.assertEqual(effect(0.5), (128, 0, 128))

    def test_preset_effect(self):
        effect = effects.make_preset("ember", period=2.0)
        self.assertEqual(effect(0.0), (255, 77, 0))
        self.assertEqual(effect(1.0), (255, 234, 0))

    def test_shift_needs_two_colors(self):
        with self.assertRaises(ValueError):
            effects.make_shift([(1, 2, 3)])


class TimingTests(unittest.TestCase):
    def test_clamp_interval(self):
        self.assertEqual(effects.clamp_interval(0.1), 0.1)
        self.assertEqual(effects.clamp_interval(0.001), effects.MIN_INTERVAL)
        self.assertEqual(effects.MIN_INTERVAL, 0.011)
        self.assertEqual(effects.DEFAULT_INTERVAL, 0.1)

    def test_plan_total_time(self):
        self.assertIsNone(effects.plan_total_time(10.0))
        self.assertEqual(effects.plan_total_time(10.0, repeat=2), 20.0)
        self.assertEqual(effects.plan_total_time(10.0, duration=5), 5.0)
        self.assertEqual(effects.plan_total_time(10.0, repeat=2, duration=5), 5.0)
        self.assertEqual(effects.plan_total_time(10.0, repeat=2, duration=50), 20.0)
        with self.assertRaises(ValueError):
            effects.plan_total_time(10.0, repeat=-1)
        with self.assertRaises(ValueError):
            effects.plan_total_time(10.0, duration=0)

    def test_iter_effect_count(self):
        effect = effects.make_steady((1, 2, 3))
        ticks = list(effects.iter_effect(effect, 0.1, 1.0))
        self.assertEqual(len(ticks), 10)
        self.assertEqual(ticks[0], (0, 0.0, (1, 2, 3)))
        self.assertEqual(ticks[-1][0], 9)
        self.assertAlmostEqual(ticks[-1][1], 0.9)

    def test_iter_effect_non_integer_period(self):
        effect = effects.make_steady((1, 2, 3))
        ticks = list(effects.iter_effect(effect, 0.1, 2.4))
        self.assertEqual(len(ticks), 24)
        # no tick lands exactly on the loop boundary, so the loop wraps cleanly
        self.assertLess(ticks[-1][1], 2.4)

    def test_iter_effect_empty(self):
        effect = effects.make_steady((1, 2, 3))
        self.assertEqual(list(effects.iter_effect(effect, 0.1, 0.0)), [])

    def test_iter_effect_clamps_interval(self):
        effect = effects.make_steady((1, 2, 3))
        ticks = list(effects.iter_effect(effect, 0.001, 0.1))
        self.assertEqual(len(ticks), math.ceil(0.1 / effects.MIN_INTERVAL - 1e-9))
        self.assertAlmostEqual(ticks[1][1], effects.MIN_INTERVAL)


if __name__ == "__main__":
    unittest.main()