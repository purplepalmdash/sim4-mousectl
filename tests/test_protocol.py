import unittest

from sims4_mousectl import protocol


class ProtocolTests(unittest.TestCase):
    def test_frame_is_report_id_plus_32_bytes(self):
        frame = protocol.make_frame(b"\x07\x00")
        self.assertEqual(len(frame), 33)
        self.assertEqual(frame[0], 0x00)
        self.assertEqual(frame[1:3], b"\x07\x00")
        self.assertEqual(frame[3:], bytes(30))

    def test_payload_too_long_rejected(self):
        with self.assertRaises(ValueError):
            protocol.make_frame(bytes(33))

    def test_led_color_frame(self):
        frame = protocol.led_color_frame((0xFF, 0x12, 0x34))
        self.assertEqual(frame, bytes([0x00, 0x07, 0x00, 0xFF, 0x12, 0x34]) + bytes(27))
        self.assertEqual(len(frame), 33)

    def test_led_color_clamps_values(self):
        frame = protocol.led_color_frame((300, -5, 128))
        self.assertEqual(frame[3:6], bytes([255, 0, 128]))

    def test_stop_sequence_frame_is_all_zero(self):
        frame = protocol.stop_sequence_frame()
        self.assertEqual(frame, bytes(33))

    def test_save_and_firmware_frames(self):
        self.assertEqual(protocol.save_frame()[:3], bytes([0x00, 0x09, 0x00]))
        self.assertEqual(protocol.firmware_query_frame()[:3], bytes([0x00, 0x10, 0x00]))
        self.assertEqual(len(protocol.save_frame()), 33)
        self.assertEqual(len(protocol.firmware_query_frame()), 33)

    def test_resolution_frames(self):
        self.assertEqual(protocol.resolution_frame(1600)[:4], bytes([0x00, 0x03, 0x00, 0x01]))
        self.assertEqual(protocol.resolution_frame(1200)[:4], bytes([0x00, 0x03, 0x00, 0x02]))
        self.assertEqual(protocol.resolution_frame(800)[:4], bytes([0x00, 0x03, 0x00, 0x03]))
        self.assertEqual(protocol.resolution_frame(400)[:4], bytes([0x00, 0x03, 0x00, 0x04]))
        self.assertEqual(len(protocol.resolution_frame(800)), 33)
        for bad in (0, 1000, "800", True):
            with self.assertRaises(ValueError):
                protocol.resolution_frame(bad)

    def test_polling_rate_frames(self):
        self.assertEqual(protocol.polling_rate_frame(500)[:4], bytes([0x00, 0x04, 0x00, 0x02]))
        self.assertEqual(protocol.polling_rate_frame(250)[:4], bytes([0x00, 0x04, 0x00, 0x03]))
        self.assertEqual(protocol.polling_rate_frame(125)[:4], bytes([0x00, 0x04, 0x00, 0x04]))
        self.assertEqual(len(protocol.polling_rate_frame(125)), 33)
        for bad in (0, 1000, "500", False):
            with self.assertRaises(ValueError):
                protocol.polling_rate_frame(bad)

    def test_parse_firmware(self):
        self.assertEqual(protocol.parse_firmware(b"\x50\x01"), "1.50")
        self.assertEqual(protocol.parse_firmware(b"\x07\x02"), "2.07")
        self.assertIsNone(protocol.parse_firmware(None))
        self.assertIsNone(protocol.parse_firmware(b""))
        self.assertIsNone(protocol.parse_firmware(b"\x50"))


if __name__ == "__main__":
    unittest.main()