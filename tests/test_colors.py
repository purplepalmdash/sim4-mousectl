import unittest

from sims4_mousectl import colors


class ColorTests(unittest.TestCase):
    def test_hex_forms(self):
        self.assertEqual(colors.parse_color("#ff8800"), (255, 136, 0))
        self.assertEqual(colors.parse_color("ff8800"), (255, 136, 0))
        self.assertEqual(colors.parse_color("#FF8800"), (255, 136, 0))
        self.assertEqual(colors.parse_color("#f80"), (255, 136, 0))
        self.assertEqual(colors.parse_color("000000"), (0, 0, 0))
        self.assertEqual(colors.parse_color("ffffff"), (255, 255, 255))

    def test_rgb_function(self):
        self.assertEqual(colors.parse_color("rgb(1, 2, 3)"), (1, 2, 3))
        self.assertEqual(colors.parse_color("RGB(255,0,128)"), (255, 0, 128))

    def test_named_colors(self):
        self.assertEqual(colors.parse_color("red"), (255, 0, 0))
        self.assertEqual(colors.parse_color("Blue"), (0, 0, 255))
        self.assertEqual(colors.parse_color("sims"), (25, 255, 0))
        self.assertEqual(colors.parse_color("sims green"), (25, 255, 0))
        self.assertEqual(colors.parse_color("warm white"), (255, 214, 170))

    def test_invalid_colors(self):
        for bad in ("", "nope", "#12", "#12345", "rgb(300,0,0)", "rgb(1,2)", "1234567"):
            with self.subTest(bad=bad):
                with self.assertRaises(colors.ColorError):
                    colors.parse_color(bad)

    def test_format_color(self):
        self.assertEqual(colors.format_color((255, 136, 0)), "#ff8800")
        self.assertEqual(colors.format_color((0, 0, 0)), "#000000")

    def test_scale_and_lerp(self):
        self.assertEqual(colors.scale_rgb((200, 100, 50), 0.5), (100, 50, 25))
        self.assertEqual(colors.scale_rgb((200, 100, 50), 0.0), (0, 0, 0))
        self.assertEqual(colors.scale_rgb((200, 100, 50), 2.0), (200, 100, 50))
        self.assertEqual(colors.lerp_rgb((0, 0, 0), (200, 100, 50), 0.5), (100, 50, 25))
        self.assertEqual(colors.lerp_rgb((0, 0, 0), (200, 100, 50), 0.0), (0, 0, 0))
        self.assertEqual(colors.lerp_rgb((0, 0, 0), (200, 100, 50), 1.0), (200, 100, 50))

    def test_hsv_to_rgb(self):
        self.assertEqual(colors.hsv_to_rgb(0.0, 1.0, 1.0), (255, 0, 0))
        self.assertEqual(colors.hsv_to_rgb(1 / 3, 1.0, 1.0), (0, 255, 0))
        self.assertEqual(colors.hsv_to_rgb(2 / 3, 1.0, 1.0), (0, 0, 255))
        self.assertEqual(colors.hsv_to_rgb(0.5, 1.0, 1.0), (0, 255, 255))
        self.assertEqual(colors.hsv_to_rgb(0.0, 0.0, 1.0), (255, 255, 255))
        self.assertEqual(colors.hsv_to_rgb(1.25, 1.0, 1.0), (128, 255, 0))

    def test_parse_color_list(self):
        self.assertEqual(colors.parse_color_list(["red,blue"]), ((255, 0, 0), (0, 0, 255)))
        self.assertEqual(colors.parse_color_list(["red", "green", "blue"]),
                         ((255, 0, 0), (0, 255, 0), (0, 0, 255)))
        with self.assertRaises(colors.ColorError):
            colors.parse_color_list(["red"])
        with self.assertRaises(colors.ColorError):
            colors.parse_color_list(["red,"])
        self.assertEqual(colors.parse_color_list([" red , blue "]), ((255, 0, 0), (0, 0, 255)))


if __name__ == "__main__":
    unittest.main()