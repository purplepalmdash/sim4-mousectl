import copy
import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from sims4_mousectl import protocol
from sims4_mousectl.panel import state as st
from sims4_mousectl.panel.controller import ConfigStore, PanelController
from sims4_mousectl.panel.server import TOKEN_HEADER, make_server, server_url


def frame_cmd(frame):
    """Return the first 3 payload bytes of a 33-byte frame as hex (report id stripped)."""
    return frame[1:4].hex()


class StateTests(unittest.TestCase):
    def test_defaults_and_roundtrip(self):
        state = st.normalize_state({})
        self.assertEqual(state, st.DEFAULT_STATE)
        self.assertEqual(st.normalize_state(state), state)

    def test_partial_state_is_filled_from_defaults(self):
        state = st.normalize_state({"cpi": 800})
        self.assertEqual(state["cpi"], 800)
        self.assertEqual(state["effect"], "steady")
        self.assertEqual(state["color"], [255, 0, 0])

    def test_rejections(self):
        bad = [
            "nope",
            {"effect": "disco"},
            {"color": [0, 0]},
            {"color": [0, 0, 256]},
            {"color": [0, 0, "1"]},
            {"color": [0, 0, True]},
            {"brightness": "max"},
            {"preset": "rainbow"},
            {"custom_colors": [[0, 0, 0]]},
            {"custom_colors": [[0, 0, 0]] * 7},
            {"custom_colors": [[0, 0, 0], [0, 0, 0, 0]]},
            {"cpi": 1000},
            {"cpi": True},
            {"polling": 1000},
            {"polling": 500.0},
            {"unknown_field": 1},
        ]
        for raw in bad:
            with self.subTest(raw=raw):
                with self.assertRaises(st.StateError):
                    st.normalize_state(raw)

    def test_custom_colors_bounds_accepted(self):
        st.normalize_state({"custom_colors": [[1, 2, 3], [4, 5, 6]]})
        st.normalize_state({"custom_colors": [[0, 0, 0]] * 6})

    def test_scaling_and_signature(self):
        state = st.normalize_state({"color": [200, 100, 50], "brightness": "low"})
        self.assertEqual(st.scaled((200, 100, 50), state), (70, 35, 18))  # 0.35 factor, rounded
        sig = st.lighting_signature(state)
        same = st.normalize_state({"color": [200, 100, 50], "brightness": "low", "cpi": 800})
        self.assertEqual(sig, st.lighting_signature(same))
        other = st.normalize_state({"color": [201, 100, 50], "brightness": "low"})
        self.assertNotEqual(sig, st.lighting_signature(other))

    def test_preset_summaries_has_five_entries(self):
        presets = st.preset_summaries()
        self.assertEqual([p["name"] for p in presets], ["aurora", "ember", "ocean", "spectrum", "custom"])
        self.assertTrue(all(len(p["stops"]) >= 2 for p in presets))

    def test_preset_stops_and_period(self):
        state = st.normalize_state({"preset": "ember"})
        self.assertEqual(st.preset_stops(state), list(st.effects.PRESETS["ember"]["stops"]))
        self.assertEqual(st.preset_period(state), 22.0)
        custom = st.normalize_state({"preset": "custom", "custom_colors": [[1, 2, 3], [4, 5, 6]]})
        self.assertEqual(st.preset_stops(custom), [(1, 2, 3), (4, 5, 6)])
        self.assertEqual(st.preset_period(custom), st.CUSTOM_PERIOD)


class ConfigStoreTests(unittest.TestCase):
    def test_roundtrip_and_bad_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "panel.json"
            store = ConfigStore(path)
            self.assertIsNone(store.load())
            store.save({"a": 1})
            self.assertEqual(store.load(), {"a": 1})
            path.write_text("{not json", encoding="utf-8")
            self.assertIsNone(store.load())


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = Path(self.tmp.name) / "panel.json"
        self.ctrl = self.make()

    def tearDown(self):
        self.ctrl.shutdown()
        self.tmp.cleanup()

    def make(self):
        c = PanelController(dry_run=True, config_path=self.cfg, command_delay=0)
        return c

    def take(self):
        frames = list(self.ctrl.dry_frames)
        self.ctrl.dry_frames.clear()
        return frames

    def wait_frames(self, count, timeout=1.5):
        deadline = time.monotonic() + timeout
        while len(self.ctrl.dry_frames) < count and time.monotonic() < deadline:
            time.sleep(0.02)
        return self.ctrl.dry_frames

    def test_start_applies_default_profile(self):
        snap = self.ctrl.start()
        frames = self.take()
        self.assertEqual([frame_cmd(f) for f in frames], ["0700ff", "000000", "030001", "040002"])
        self.assertEqual(frames[0], protocol.led_color_frame((255, 0, 0)))
        self.assertEqual(frames[1], protocol.stop_sequence_frame())
        self.assertEqual(frames[2], protocol.resolution_frame(1600))
        self.assertEqual(frames[3], protocol.polling_rate_frame(500))
        self.assertTrue(snap["device"]["online"])
        self.assertTrue(snap["device"]["dry_run"])
        self.assertEqual(snap["current_profile"], "The Sims 4 Config")
        self.assertTrue(snap["applied"])

    def test_color_change_sends_only_lighting_frames(self):
        self.ctrl.start()
        self.take()
        snap = self.ctrl.apply_state({**self.ctrl.state, "color": [0, 255, 0]})
        frames = self.take()
        self.assertEqual(frames, [protocol.led_color_frame((0, 255, 0)), protocol.stop_sequence_frame()])
        self.assertEqual(snap["state"]["color"], [0, 255, 0])

    def test_brightness_scales_steady_color(self):
        self.ctrl.start()
        self.take()
        self.ctrl.apply_state({**self.ctrl.state, "color": [255, 0, 0], "brightness": "medium"})
        frames = self.take()
        self.assertEqual(frames[0], protocol.led_color_frame((166, 0, 0)))  # round(255 * 0.65)

    def test_cpi_and_polling_only(self):
        self.ctrl.start()
        self.take()
        self.ctrl.apply_state({**self.ctrl.state, "cpi": 800, "polling": 125})
        frames = self.take()
        self.assertEqual(frames, [protocol.resolution_frame(800), protocol.polling_rate_frame(125)])
        self.assertEqual(frame_cmd(frames[0]), "030003")
        self.assertEqual(frame_cmd(frames[1]), "040004")

    def test_off_sends_black_and_stop(self):
        self.ctrl.start()
        self.take()
        self.ctrl.apply_state({**self.ctrl.state, "effect": "off"})
        frames = self.take()
        self.assertEqual(frames, [protocol.led_color_frame((0, 0, 0)), protocol.stop_sequence_frame()])

    def test_colorshift_streams_and_stops(self):
        self.ctrl.start()
        self.take()
        self.ctrl.apply_state({**self.ctrl.state, "effect": "colorshift", "preset": "ember", "brightness": "high"})
        self.wait_frames(2)
        frames = self.take()
        self.assertGreaterEqual(len(frames), 2)
        for frame in frames:
            self.assertEqual(frame[:3], bytes([0x00, 0x07, 0x00]))
        # first frame of ember is the first gradient stop (255, 77, 0)
        self.assertEqual(frames[0], protocol.led_color_frame((255, 77, 0)))
        # switching back to steady stops the worker
        self.ctrl.apply_state({**self.ctrl.state, "effect": "steady", "color": [10, 20, 30]})
        steady_frames = self.take()
        self.assertEqual(steady_frames, [protocol.led_color_frame((10, 20, 30)), protocol.stop_sequence_frame()])
        time.sleep(0.25)
        self.assertEqual(self.take(), [])

    def test_colorshift_custom_colors_and_brightness(self):
        self.ctrl.start()
        self.take()
        self.ctrl.apply_state({
            **self.ctrl.state,
            "effect": "colorshift",
            "preset": "custom",
            "custom_colors": [[255, 0, 0], [0, 0, 255]],
            "brightness": "low",
        })
        self.wait_frames(1)
        frames = self.take()
        self.assertEqual(frames[0], protocol.led_color_frame((89, 0, 0)))  # round(255 * 0.35)

    def test_live_preview_off_stages_and_on_applies(self):
        self.ctrl.start()
        self.take()
        snap = self.ctrl.set_live_preview(False)
        self.assertFalse(snap["live_preview"])
        snap = self.ctrl.apply_state({**self.ctrl.state, "color": [0, 0, 255], "cpi": 400})
        self.assertEqual(self.take(), [])
        self.assertFalse(snap["applied"])
        self.assertEqual(snap["state"]["color"], [0, 0, 255])
        snap = self.ctrl.set_live_preview(True)
        frames = self.take()
        self.assertEqual([frame_cmd(f) for f in frames], ["070000", "000000", "030004", "040002"])
        self.assertTrue(snap["applied"])
        self.assertEqual(frames[0], protocol.led_color_frame((0, 0, 255)))
        self.assertEqual(frames[2], protocol.resolution_frame(400))

    def test_save_and_revert_and_persistence(self):
        self.ctrl.start()
        self.take()
        self.ctrl.apply_state({**self.ctrl.state, "color": [1, 2, 3], "cpi": 800})
        self.take()
        snap = self.ctrl.save()
        frames = self.take()
        self.assertEqual(frames[-1], protocol.save_frame())
        self.assertEqual(snap["saved_state"], snap["state"])
        # further edit, then revert
        self.ctrl.apply_state({**self.ctrl.state, "color": [9, 9, 9]})
        self.take()
        snap = self.ctrl.revert()
        frames = self.take()
        self.assertEqual(snap["state"]["color"], [1, 2, 3])
        self.assertEqual(frames[0], protocol.led_color_frame((1, 2, 3)))
        # a fresh controller reloads saved state and active profile from disk
        self.ctrl.shutdown()
        ctrl2 = self.make()
        try:
            snap2 = ctrl2.start()
            self.assertEqual(snap2["state"]["color"], [1, 2, 3])
            self.assertEqual(snap2["saved_state"], snap["saved_state"])
            self.assertEqual(snap2["profiles"], snap["profiles"])
        finally:
            ctrl2.shutdown()

    def test_profiles_lifecycle(self):
        self.ctrl.start()
        self.take()
        snap = self.ctrl.new_profile()
        self.assertEqual(snap["current_profile"], "Custom")
        self.assertEqual(snap["profiles"], ["The Sims 4 Config", "Custom"])
        # new profile starts as a copy: no device frames
        self.assertEqual(self.take(), [])
        snap = self.ctrl.new_profile("Chill")
        self.assertEqual(snap["current_profile"], "Chill")
        self.assertEqual(self.ctrl.new_profile(None)["current_profile"], "Custom 2")
        with self.assertRaises(st.StateError):
            self.ctrl.new_profile("Chill")
        with self.assertRaises(st.StateError):
            self.ctrl.new_profile("  ")
        with self.assertRaises(st.StateError):
            self.ctrl.new_profile("x" * 41)
        # edit current profile, then switch back to the first: state + full deploy
        self.ctrl.apply_state({**self.ctrl.state, "color": [0, 0, 255]})
        self.take()
        snap = self.ctrl.select_profile("The Sims 4 Config")
        frames = self.take()
        self.assertEqual(snap["state"]["color"], [255, 0, 0])
        self.assertEqual([frame_cmd(f) for f in frames], ["0700ff", "000000", "030001", "040002"])
        with self.assertRaises(st.StateError):
            self.ctrl.select_profile("missing")
        with self.assertRaises(st.StateError):
            self.ctrl.delete_profile("The Sims 4 Config")  # active
        snap = self.ctrl.delete_profile("Chill")
        self.assertNotIn("Chill", snap["profiles"])
        with self.assertRaises(st.StateError):
            self.ctrl.delete_profile("Chill")

    def test_invalid_state_rejected_without_changing_anything(self):
        self.ctrl.start()
        self.take()
        before = copy.deepcopy(self.ctrl.state)
        with self.assertRaises(st.StateError):
            self.ctrl.apply_state({"effect": "disco"})
        self.assertEqual(self.ctrl.state, before)
        self.assertEqual(self.take(), [])

    def test_reconnect_in_dry_run_keeps_transport(self):
        self.ctrl.start()
        self.take()
        snap = self.ctrl.reconnect()
        frames = self.take()
        self.assertTrue(snap["device"]["online"])
        self.assertEqual(len(frames), 4)
        self.assertEqual(frames[0], protocol.led_color_frame((255, 0, 0)))

    def test_unknown_profile_names_are_rejected(self):
        self.ctrl.start()
        with self.assertRaises(st.StateError):
            self.ctrl.select_profile(None)
        with self.assertRaises(st.StateError):
            self.ctrl.delete_profile(123)


class LauncherTests(unittest.TestCase):
    def test_panel_argument_parser(self):
        from sims4_mousectl.panel.launcher import build_parser
        args = build_parser().parse_args(["--port", "9000", "--no-browser", "--dry-run", "--config", "/tmp/x.json"])
        self.assertEqual(args.port, 9000)
        self.assertTrue(args.no_browser)
        self.assertTrue(args.dry_run)
        self.assertEqual(args.config, "/tmp/x.json")

    def test_cli_gui_subcommand_parses(self):
        from sims4_mousectl import cli
        args = cli.build_parser().parse_args(["gui", "--no-browser", "--port", "8123"],
                                             )
        self.assertIs(args.func, cli.cmd_gui)
        self.assertTrue(args.no_browser)
        self.assertEqual(args.port, 8123)
        tray_args = cli.build_parser().parse_args(["gui", "--tray", "--open"])
        self.assertTrue(tray_args.tray)
        self.assertTrue(tray_args.open)

    def test_tray_parser_defaults(self):
        from sims4_mousectl.panel.launcher import build_parser
        panel = build_parser().parse_args([])
        self.assertFalse(panel.tray)
        self.assertFalse(panel.open)
        tray = build_parser(prog="sims4-mouse-tray", tray_default=True).parse_args([])
        self.assertTrue(tray.tray)
        self.assertFalse(tray.open)
        tray_open = build_parser(prog="sims4-mouse-tray", tray_default=True).parse_args(["--open", "--dry-run"])
        self.assertTrue(tray_open.open)
        self.assertTrue(tray_open.dry_run)
        self.assertIsNone(panel.lang)
        localized = build_parser(tray_default=True).parse_args(["--lang", "zh-TW"])
        self.assertEqual(localized.lang, "zh-TW")
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["--lang", "klingon"])

    def test_cli_gui_passes_tray_flags(self):
        from sims4_mousectl import cli
        captured = {}
        def fake_panel_main(argv):
            captured["argv"] = list(argv)
            return 0
        import sims4_mousectl.panel.launcher as launcher_mod
        original = launcher_mod.main
        launcher_mod.main = fake_panel_main
        try:
            args = cli.build_parser().parse_args(["gui", "--tray", "--open", "--lang", "ja", "--port", "9001"])
            self.assertEqual(cli.cmd_gui(args), 0)
        finally:
            launcher_mod.main = original
        self.assertEqual(captured["argv"], ["--tray", "--open", "--lang", "ja", "--port", "9001"])

    def test_default_config_path_uses_xdg(self):
        from sims4_mousectl.panel.controller import default_config_path
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": "/tmp/xdg-test"}):
            self.assertEqual(default_config_path(), Path("/tmp/xdg-test/sims4-mousectl/panel.json"))


class TrayHelperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {
            "XDG_CONFIG_HOME": str(Path(self.tmp.name) / "cfg"),
            "XDG_RUNTIME_DIR": str(Path(self.tmp.name) / "run"),
        })
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_autostart_entry_roundtrip(self):
        from sims4_mousectl.panel import tray
        path = tray.autostart_path()
        self.assertFalse(tray.autostart_enabled())
        tray.enable_autostart()
        self.assertTrue(tray.autostart_enabled())
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertIn("[Desktop Entry]", text)
        self.assertIn("Name=Sims 4 Mouse Tray", text)
        self.assertIn("Name[zh_CN]=模拟人生4 鼠标托盘", text)
        self.assertIn("Name[zh_TW]=模擬市民4 滑鼠托盤", text)
        self.assertIn("X-GNOME-Autostart-enabled=true", text)
        exec_line = next(line for line in text.splitlines() if line.startswith("Exec="))
        self.assertIn("sims4-mouse-tray", exec_line)
        self.assertIn("Icon=sims4-mouse-panel", text)
        tray.disable_autostart()
        self.assertFalse(tray.autostart_enabled())
        tray.disable_autostart()  # idempotent
        self.assertFalse(path.exists())

    def test_runtime_file_and_live_tray_url(self):
        from sims4_mousectl.panel import tray
        import socket
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        url = f"http://127.0.0.1:{port}/"
        try:
            tray.write_runtime(url, os.getpid())
            self.assertTrue(tray.runtime_path().is_file())
            self.assertEqual(tray.live_tray_url(), url)
            self.assertFalse(tray.clear_runtime(pid=os.getpid() + 1))  # not ours -> kept
            self.assertTrue(tray.runtime_path().is_file())
            tray.clear_runtime(pid=os.getpid())
            self.assertFalse(tray.runtime_path().is_file())
            self.assertIsNone(tray.live_tray_url())
            # a dead pid is ignored even if a stale runtime file remains
            proc = subprocess.Popen([sys.executable, "-c", "pass"])
            proc.wait(timeout=10)
            tray.write_runtime(url, proc.pid)
            self.assertIsNone(tray.live_tray_url())
            # a live pid with an unreachable port is ignored too
            tray.write_runtime("http://127.0.0.1:1/", os.getpid())
            self.assertIsNone(tray.live_tray_url())
            tray.clear_runtime(pid=os.getpid())
        finally:
            server.close()

    def test_read_runtime_handles_garbage(self):
        from sims4_mousectl.panel import tray
        path = tray.runtime_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json", encoding="utf-8")
        self.assertIsNone(tray.read_runtime())
        self.assertIsNone(tray.live_tray_url())
        path.write_text("[]", encoding="utf-8")
        self.assertIsNone(tray.read_runtime())

    def test_quick_actions_cover_key_states(self):
        from sims4_mousectl.panel import tray
        patches = [patch for _key, _vars, patch in tray.QUICK_ACTIONS]
        self.assertIn({"effect": "off"}, patches)
        presets = [variables["preset"] for key, variables, _patch in tray.QUICK_ACTIONS
                   if key == "tray.quick_preset"]
        self.assertEqual(presets, ["aurora", "ember", "ocean", "spectrum"])
        self.assertIn({"effect": "steady", "color": [255, 0, 0]}, patches)
        self.assertEqual(len(tray.QUICK_ACTIONS), 8)

    def test_normalize_locale(self):
        from sims4_mousectl.panel import tray
        cases = {
            "zh_CN.UTF-8": "zh-CN", "zh-CN": "zh-CN", "zh_SG": "zh-CN", "zh": "zh-CN",
            "zh_TW.UTF-8": "zh-TW", "zh_HK": "zh-TW", "zh_Hant": "zh-TW", "zh-TW": "zh-TW",
            "ja_JP.UTF-8": "ja", "ja": "ja",
            "en_US.UTF-8": "en", "C": None, "POSIX": None, "de_DE.UTF-8": None, "": None, None: None,
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(tray.normalize_locale(raw), expected)

    def test_detect_locale_and_translator(self):
        from sims4_mousectl.panel import tray
        with mock.patch.dict(os.environ, {"LANGUAGE": "", "LC_ALL": "", "LC_MESSAGES": "", "LANG": "zh_CN.UTF-8"}):
            self.assertEqual(tray.detect_locale(), "zh-CN")
            tr = tray.make_translator()
            self.assertEqual(tr.locale, "zh-CN")
            self.assertEqual(tr("tray.open"), "打开控制面板")
            self.assertEqual(tr("tray.fw", {"fw": "1.50"}), "固件 1.50")
            self.assertEqual(tr("tray.quick_red"), "红色常亮")
            self.assertEqual(tray.quick_action_label(tr, "tray.quick_preset", {"preset": "aurora"}),
                             "色彩渐变：极光")
            self.assertEqual(tr("presets.ember.label"), "余烬")
            self.assertEqual(tr("nope.missing"), "nope.missing")
        with mock.patch.dict(os.environ, {"LANGUAGE": "zh_TW:en_US", "LC_ALL": "", "LC_MESSAGES": "", "LANG": "en_US.UTF-8"}):
            self.assertEqual(tray.detect_locale(), "zh-TW")
            tr = tray.make_translator()
            self.assertEqual(tr("tray.open"), "開啟控制台面板")
            self.assertEqual(tr("bar.live_on"), "即時預覽 開")
        with mock.patch.dict(os.environ, {"LANGUAGE": "", "LC_ALL": "", "LC_MESSAGES": "", "LANG": "ja_JP.UTF-8"}):
            self.assertEqual(tray.make_translator()("tray.quit"), "終了")
        with mock.patch.dict(os.environ, {"LANGUAGE": "", "LC_ALL": "", "LC_MESSAGES": "", "LANG": "de_DE.UTF-8"}):
            tr = tray.make_translator()
            self.assertEqual(tr.locale, "en")
            self.assertEqual(tr("tray.open"), "Open Control Panel")
        tr_override = tray.make_translator("zh-CN")
        self.assertEqual(tr_override.locale, "zh-CN")
        with mock.patch.dict(os.environ, {"LANGUAGE": "", "LC_ALL": "", "LC_MESSAGES": "", "LANG": "C"}):
            self.assertEqual(tray.make_translator("bogus").locale, "en")

    def test_locale_files_are_complete_and_consistent(self):
        from sims4_mousectl.panel import tray
        import re
        base = tray.load_locale("en")
        self.assertEqual(base["meta"]["name"], "English")

        def flatten(data, prefix=""):
            out = {}
            for key, value in data.items():
                name = f"{prefix}{key}"
                if isinstance(value, dict):
                    out.update(flatten(value, name + "."))
                else:
                    out[name] = value
            return out

        en_flat = flatten(base)
        for code in tray.LOCALES:
            with self.subTest(code=code):
                data = tray.load_locale(code)
                self.assertTrue(data, f"missing locale {code}")
                flat = flatten(data)
                self.assertEqual(set(flat), set(en_flat), f"key mismatch in locale {code}")
                for key, value in flat.items():
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip(), f"empty value {code}:{key}")
                    placeholders = set(re.findall(r"{(\w+)}", value))
                    english_placeholders = set(re.findall(r"{(\w+)}", en_flat[key]))
                    self.assertEqual(placeholders, english_placeholders, f"placeholder mismatch {code}:{key}")

    def test_tray_locale_fallback_for_missing_translation(self):
        from sims4_mousectl.panel import tray
        tr = tray.make_translator("zh-CN")
        # a key missing from the locale file falls back to English, then to the key itself
        self.assertEqual(tr("this.key.does.not.exist"), "this.key.does.not.exist")
        self.assertEqual(tray.normalize_locale("zh_TW"), "zh-TW")
        self.assertEqual(tray._add_lang("http://127.0.0.1:1/", "zh-CN"),
                         "http://127.0.0.1:1/?lang=zh-CN")
        self.assertEqual(tray._add_lang("http://127.0.0.1:1/?x=1", None), "http://127.0.0.1:1/?x=1")

    def test_icon_dir_contains_icon(self):
        from sims4_mousectl.panel import tray
        icon_dir = tray.find_icon_dir()
        self.assertIsNotNone(icon_dir)
        self.assertTrue((icon_dir / "sims4-mouse-panel.svg").is_file())


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ctrl = PanelController(dry_run=True, config_path=Path(self.tmp.name) / "panel.json", command_delay=0)
        self.ctrl.start()
        self.httpd, self.token = make_server(self.ctrl, port=0)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.ctrl.shutdown()
        self.tmp.cleanup()

    def request(self, method, path, body=None, token=True, content_type="application/json", host=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {}
        if token:
            headers[TOKEN_HEADER] = self.token
        if host:
            headers["Host"] = host
        data = None
        if body is not None:
            data = body if isinstance(body, (bytes, str)) else json.dumps(body)
            if content_type:
                headers["Content-Type"] = content_type
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        return resp.status, resp.getheader("Content-Type"), raw

    def test_index_and_static(self):
        status, ctype, raw = self.request("GET", "/", token=False)
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        html = raw.decode("utf-8")
        self.assertIn(self.token, html)
        self.assertIn("The Sims 4 Mouse Config", html)
        self.assertNotIn("__SIMS4_TOKEN__", html)
        status, ctype, raw = self.request("GET", "/static/app.js", token=False)
        self.assertEqual(status, 200)
        self.assertIn("javascript", ctype)
        self.assertGreater(len(raw), 1000)
        status, _, _ = self.request("GET", "/static/app.css", token=False)
        self.assertEqual(status, 200)
        for code, needle in (("en", "Open Control Panel"), ("zh-CN", "打开控制面板"),
                             ("zh-TW", "開啟控制台面板"), ("ja", "コントロールパネルを開く")):
            status, ctype, raw = self.request("GET", f"/static/locale-{code}.json", token=False)
            self.assertEqual(status, 200, code)
            self.assertIn("application/json", ctype)
            self.assertIn(needle, json.loads(raw)["tray"]["open"])
        for bad in ("/static/../server.py", "/static/nope.js", "/nope", "/static/%2e%2e%2fserver.py"):
            status, _, _ = self.request("GET", bad, token=False)
            self.assertEqual(status, 404, bad)

    def test_security_headers(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", "/")
        resp = conn.getresponse()
        resp.read()
        self.assertIn("default-src 'self'", resp.getheader("Content-Security-Policy") or "")
        self.assertIn("frame-ancestors 'none'", resp.getheader("Content-Security-Policy") or "")
        self.assertEqual(resp.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(resp.getheader("Cache-Control"), "no-store")
        conn.close()

    def test_invalid_host_rejected(self):
        status, _, _ = self.request("GET", "/", token=False, host="evil.example:80")
        self.assertEqual(status, 400)

    def test_api_requires_token(self):
        status, _, raw = self.request("GET", "/api/state", token=False)
        self.assertEqual(status, 403)
        status, _, _ = self.request("POST", "/api/state", body={"state": self.ctrl.state}, token=False)
        self.assertEqual(status, 403)
        status, ctype, raw = self.request("GET", "/api/state")
        self.assertEqual(status, 200)
        payload = json.loads(raw)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["snapshot"]["state"], self.ctrl.state)

    def test_state_roundtrip_and_errors(self):
        new_state = {**self.ctrl.state, "color": [0, 0, 255], "cpi": 400}
        status, _, raw = self.request("POST", "/api/state", body={"state": new_state})
        self.assertEqual(status, 200)
        payload = json.loads(raw)
        self.assertEqual(payload["snapshot"]["state"]["color"], [0, 0, 255])
        self.assertEqual(payload["snapshot"]["state"]["cpi"], 400)
        # held frames were recorded on the dry-run transport
        self.assertTrue(any(f[1:4] == bytes([0x07, 0x00, 0x00]) for f in self.ctrl.dry_frames))
        # invalid payloads
        status, _, raw = self.request("POST", "/api/state", body={"state": {"cpi": 1234}})
        self.assertEqual(status, 400)
        self.assertIn("cpi", json.loads(raw)["error"].lower())
        status, _, _ = self.request("POST", "/api/state", body={"nope": 1})
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/api/state", body="not json at all")
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/api/state", body=[1, 2])
        self.assertEqual(status, 400)
        status, _, _ = self.request("POST", "/api/state", body={"state": new_state}, content_type="text/plain")
        self.assertEqual(status, 415)
        status, _, _ = self.request("POST", "/api/nope", body={})
        self.assertEqual(status, 404)

    def test_actions(self):
        status, _, raw = self.request("POST", "/api/live-preview", body={"on": False})
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(raw)["snapshot"]["live_preview"])
        status, _, _ = self.request("POST", "/api/live-preview", body={"on": "yes"})
        self.assertEqual(status, 400)
        status, _, raw = self.request("POST", "/api/save", body={})
        self.assertEqual(status, 200)
        payload = json.loads(raw)
        self.assertIn("flash", payload["message"].lower())
        self.assertEqual(payload["snapshot"]["saved_state"], payload["snapshot"]["state"])
        status, _, raw = self.request("POST", "/api/revert", body={})
        self.assertEqual(status, 200)
        self.assertIn("revert", json.loads(raw)["message"].lower())
        status, _, raw = self.request("POST", "/api/profiles/new", body={"name": "Night"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["snapshot"]["current_profile"], "Night")
        status, _, raw = self.request("POST", "/api/profiles/select", body={"name": "The Sims 4 Config"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["snapshot"]["current_profile"], "The Sims 4 Config")
        status, _, _ = self.request("POST", "/api/profiles/select", body={"name": "missing"})
        self.assertEqual(status, 400)
        status, _, raw = self.request("POST", "/api/profiles/delete", body={"name": "Night"})
        self.assertEqual(status, 200)
        self.assertNotIn("Night", json.loads(raw)["snapshot"]["profiles"])
        status, _, raw = self.request("POST", "/api/reconnect", body={})
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(raw)["snapshot"]["device"]["online"])
        self.assertEqual(server_url(self.httpd), f"http://127.0.0.1:{self.port}/")

    def test_body_too_large(self):
        big = "x" * (70 * 1024)
        status, _, _ = self.request("POST", "/api/state", body=big)
        self.assertEqual(status, 413)


if __name__ == "__main__":
    unittest.main()