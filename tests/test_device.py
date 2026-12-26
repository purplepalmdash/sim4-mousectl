import os
import tempfile
import unittest

from sims4_mousectl import device, protocol


def _make_hidraw(root, name, uevent, descriptor=b""):
    dev = os.path.join(root, name, "device")
    os.makedirs(dev, exist_ok=True)
    with open(os.path.join(dev, "uevent"), "w", encoding="utf-8") as fh:
        fh.write(uevent)
    if descriptor is not None:
        with open(os.path.join(dev, "report_descriptor"), "wb") as fh:
            fh.write(descriptor)


SS_MOUSE_ID = "HID_ID=0003:00001038:00001386\nHID_NAME=SteelSeries The Sims 4 Gaming Mouse\n"
OTHER_ID = "HID_ID=0003:0000046D:0000C52B\nHID_NAME=Logitech USB Receiver\n"


class DeviceDiscoveryTests(unittest.TestCase):
    def test_parse_hid_id(self):
        self.assertEqual(device._parse_hid_id(SS_MOUSE_ID), (3, 0x1038, 0x1386))
        self.assertIsNone(device._parse_hid_id("HID_NAME=foo\n"))
        self.assertIsNone(device._parse_hid_id("HID_ID=zz:00:00\n"))

    def test_picks_vendor_interface(self):
        with tempfile.TemporaryDirectory() as root:
            _make_hidraw(root, "hidraw0", SS_MOUSE_ID, b"\x05\x01\x09\x02")   # mouse interface
            _make_hidraw(root, "hidraw1", SS_MOUSE_ID, b"\x06\xc0\xff\x09")   # vendor interface 0xFFC0
            _make_hidraw(root, "hidraw2", OTHER_ID, b"\x06\xc0\xff\x09")      # other device, same page
            _make_hidraw(root, "hidraw3", SS_MOUSE_ID, b"\x05\x01\x09\x06")   # keyboard interface
            self.assertEqual(device.find_device(root), "/dev/hidraw1")
            cands = device.list_candidates(root)
            self.assertEqual([c.path for c in cands], ["/dev/hidraw0", "/dev/hidraw1", "/dev/hidraw3"])
            self.assertEqual([c.vendor_interface for c in cands], [False, True, False])

    def test_falls_back_to_first_node_without_descriptors(self):
        with tempfile.TemporaryDirectory() as root:
            _make_hidraw(root, "hidraw4", SS_MOUSE_ID, descriptor=None)
            self.assertEqual(device.find_device(root), "/dev/hidraw4")

    def test_missing_device(self):
        with tempfile.TemporaryDirectory() as root:
            _make_hidraw(root, "hidraw0", OTHER_ID, b"\x06\xc0\xff")
            with self.assertRaises(device.MouseNotFoundError):
                device.find_device(root)

    def test_missing_sysfs(self):
        with self.assertRaises(device.MouseNotFoundError):
            device.find_device("/nonexistent/sysfs/hidraw")

    def test_dry_run_transport(self):
        t = device.DryRunTransport().open()
        frame = protocol.led_color_frame((1, 2, 3))
        t.write(frame)
        self.assertEqual(t.frames, [frame])
        self.assertIsNone(t.read(0.01))
        t.close()
        with self.assertRaises(ValueError):
            t.write(b"\x00" * 32)


if __name__ == "__main__":
    unittest.main()