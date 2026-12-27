#!/usr/bin/env python3
"""End-to-end smoke test of the graphical panel in headless Chromium.

Starts a dry-run panel server in-process (no hardware, temp config), drives the
real UI with Playwright and verifies both the rendered controls and the frames
the controller would send to the mouse.

Usage:
    python3 scripts/ui_smoke.py                 # run the checks
    python3 scripts/ui_smoke.py --screenshot /tmp/panel-smoke.png

Requires the optional ``playwright`` Python package with Chromium installed:
    pip install playwright && python -m playwright install chromium
Exit codes: 0 = passed, 1 = failed, 77 = playwright unavailable (skipped).
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sims4_mousectl import protocol  # noqa: E402
from sims4_mousectl.panel.controller import PanelController  # noqa: E402
from sims4_mousectl.panel.server import make_server, server_url  # noqa: E402


class Checker:
    def __init__(self) -> None:
        self.count = 0

    def check(self, condition: bool, message: str) -> None:
        self.count += 1
        if not condition:
            raise AssertionError(message)
        print(f"  ok {self.count:02d} - {message}")


def wait_until(predicate, timeout: float = 3.0, interval: float = 0.04, label: str = "condition"):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    raise AssertionError("%s was not met within %.1fs" % (label, timeout))


def run(screenshot: str = None) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("SKIPPED: the optional 'playwright' package is not installed")
        return 77

    check = Checker()
    tmp = tempfile.TemporaryDirectory(prefix="sims4-ui-smoke-")
    ctrl = PanelController(dry_run=True, config_path=Path(tmp.name) / "panel.json", command_delay=0)
    httpd, _token = make_server(ctrl, port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    url = server_url(httpd)
    ctrl.start()
    console_errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1366, "height": 820}, locale="en-US")
            page.on("pageerror", lambda e: console_errors.append(str(e)))
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("dialog", lambda d: d.accept("Smoke Profile") if d.type == "prompt" else d.accept())
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(250)

            print("loading and layout")
            check.check("Sims 4 Config" in page.title(), "page title mentions the profile")
            check.check("Connected (dry-run)" in page.locator("#deviceText").inner_text(),
                        "device pill shows dry-run connection")
            check.check(page.locator(".mouse-wrap").evaluate("el => el.classList.contains('show-top')"),
                        "top view is the default")

            print("LED dialog: steady colour")
            page.click(".hotspot-led")
            page.wait_for_timeout(150)
            check.check(page.locator("#modalBackdrop").is_visible(), "clicking the LED chip opens the dialog")
            page.fill("#inHex", "19ff00")
            page.press("#inHex", "Enter")
            wait_until(lambda: ctrl.state["color"] == [25, 255, 0])
            check.check(True, "hex field sets the steady colour to #19ff00")
            check.check(any(f == protocol.led_color_frame((25, 255, 0)) for f in ctrl.dry_frames),
                        "the colour frame was sent to the simulated mouse")
            page.fill("#inR", "10")
            page.press("#inR", "Enter")
            wait_until(lambda: ctrl.state["color"][0] == 10)
            check.check(True, "R field updates the colour")
            page.click('#brightnessSeg button[data-value="medium"]')
            wait_until(lambda: ctrl.state["brightness"] == "medium")
            check.check(True, "brightness segment switches to medium")

            print("LED dialog: Color Shift presets")
            mark = len(ctrl.dry_frames)
            page.click('#effectSeg button[data-value="colorshift"]')
            wait_until(lambda: ctrl.state["effect"] == "colorshift")
            check.check(page.locator("#pickerCol").evaluate("el => el.classList.contains('disabled')"),
                        "colour picker is disabled while a preset is active")
            check.check(page.locator("#shiftBlock").is_visible(), "preset block is visible")
            page.click('.preset-item[data-preset="ember"]')
            wait_until(lambda: ctrl.state["preset"] == "ember")
            check.check(True, "choosing Ember updates the state")
            stream = wait_until(lambda: [f for f in ctrl.dry_frames[mark:] if f[1] == 0x07 and f[2] == 0x00]
                                if sum(1 for f in ctrl.dry_frames[mark:] if f[1] == 0x07) >= 2 else None)
            check.check(len(stream) >= 2 and all(f[1] == 0x07 and f[2] == 0x00 for f in ctrl.dry_frames[mark:]),
                        "colour-shift frames all use command 0x07 selector 0x00")
            page.click('.preset-item[data-preset="custom"]')
            wait_until(lambda: ctrl.state["preset"] == "custom")
            check.check(page.locator("#customStops").is_visible(), "custom stop editors appear")
            stop = page.locator('#customStops input[data-stop="1"]')
            page.evaluate("(el) => { el.value = '#00ff00'; el.dispatchEvent(new Event('input', {bubbles: true})); }",
                          stop.element_handle())
            wait_until(lambda: ctrl.state["custom_colors"][1] == [0, 255, 0])
            check.check(True, "custom gradient stop colour is applied")
            page.click('#effectSeg button[data-value="off"]')
            wait_until(lambda: ctrl.state["effect"] == "off")
            check.check(ctrl.dry_frames[-1] == protocol.stop_sequence_frame(), "Off sends the all-zero stop frame")
            page.keyboard.press("Escape")
            page.wait_for_timeout(120)
            check.check(page.locator("#modalBackdrop").is_hidden(), "Escape closes the dialog")

            print("sensor widgets")
            page.click(".hotspot-led")
            page.click('#effectSeg button[data-value="steady"]')
            page.keyboard.press("Escape")
            wait_until(lambda: ctrl.state["effect"] == "steady")
            rect = page.locator("#cpiGauge").bounding_box()
            ang = math.radians(225)  # second tick (800 DPI)
            page.mouse.click(rect["x"] + (70 + 50 * math.cos(ang)) / 140 * rect["width"],
                             rect["y"] + (70 + 50 * math.sin(ang)) / 140 * rect["height"])
            wait_until(lambda: ctrl.state["cpi"] == 800)
            check.check(page.locator("#cpiValue").inner_text() == "800", "clicking the CPI ring selects 800 DPI")
            page.focus("#cpiGauge")
            page.keyboard.press("ArrowRight")
            wait_until(lambda: ctrl.state["cpi"] == 1200)
            check.check(True, "arrow key steps CPI up to 1200")
            page.locator("#pollTicks span").nth(0).click()
            wait_until(lambda: ctrl.state["polling"] == 125)
            check.check(page.locator("#pollValue").inner_text() == "125", "polling tick selects 125 Hz")

            print("live preview, save, revert")
            page.click("#liveBtn")
            wait_until(lambda: ctrl.live_preview is False, label="live_preview off")
            frames_before = len(ctrl.dry_frames)
            page.locator("#cpiScale button", has_text="400").click()
            wait_until(lambda: ctrl.state["cpi"] == 400, label="cpi 400")
            time.sleep(0.15)
            check.check(len(ctrl.dry_frames) == frames_before, "live preview off stages CPI changes (no frames)")
            check.check("staged" in page.locator("#statusText").inner_text(), "status text says changes are staged")
            page.click("#liveBtn")
            wait_until(lambda: ctrl.live_preview is True and ctrl.snapshot()["applied"], label="live_preview on applied")
            check.check(True, "live preview on re-applies the state")
            page.click("#saveBtn")
            wait_until(lambda: ctrl.saved_state["cpi"] == 400, label="saved cpi 400")
            check.check(protocol.save_frame() in ctrl.dry_frames, "SAVE sends the 0x09 flash-save frame")
            page.click(".hotspot-led")
            page.click('#effectSeg button[data-value="steady"]')
            page.fill("#inHex", "ffff00")
            page.press("#inHex", "Enter")
            wait_until(lambda: ctrl.state["color"] == [255, 255, 0], label="color yellow")
            page.keyboard.press("Escape")
            page.click("#revertBtn")
            wait_until(lambda: ctrl.state == ctrl.saved_state, label="revert equals saved")
            check.check(True, "REVERT restores the last saved state")

            print("profiles")
            page.click("#newProfileBtn")
            wait_until(lambda: ctrl.snapshot()["current_profile"] == "Smoke Profile")
            wait_until(lambda: "Smoke Profile" in page.locator("#profileList").inner_text())
            check.check(True, "NEW profile appears in sidebar")
            page.locator(".profile-btn", has_text="The Sims 4 Config").click()
            wait_until(lambda: ctrl.snapshot()["current_profile"] == "The Sims 4 Config")
            page.locator(".profile-btn.active", has_text="The Sims 4 Config").wait_for()
            check.check(True, "clicking a profile switches back to it")
            item = page.locator("#profileList li", has_text="Smoke Profile")
            item.hover()
            item.locator(".profile-del").click()
            wait_until(lambda: "Smoke Profile" not in ctrl.snapshot()["profiles"])
            wait_until(lambda: "Smoke Profile" not in page.locator("#profileList").inner_text())
            check.check(True, "deleting a non-active profile works")

            print("view toggle and sidebar")
            page.click('.view-btn[data-view="left"]')
            page.wait_for_timeout(120)
            check.check(page.locator(".mouse-wrap").evaluate("el => el.classList.contains('show-left')"),
                        "LEFT view toggle shows the side illustration")
            page.click('.view-btn[data-view="top"]')
            page.click("#configsBtn")
            check.check(page.locator("#app").evaluate("el => el.classList.contains('sidebar-collapsed')"),
                        "CONFIGS button collapses the sidebar")
            page.click("#configsBtn")

            print("i18n / language selector")
            options = page.locator("#langSelect option").all_inner_texts()
            check.check(options == ["English", "简体中文", "繁體中文", "日本語"],
                        "language selector offers en / zh-CN / zh-TW / ja")
            page.select_option("#langSelect", "zh-CN")
            wait_until(lambda: page.locator("#revertBtn").inner_text() == "还原")
            check.check("实时预览" in page.locator("#liveLabel").inner_text(), "Chinese: live preview label translated")
            check.check("灵敏度 1" in page.locator(".cpi-widget .section-title").inner_text(),
                        "Chinese: CPI heading translated")
            check.check("模拟人生 4 鼠标配置" in page.title(), "Chinese: page title translated")
            check.check(page.evaluate("document.documentElement.lang") == "zh-CN", "Chinese: <html lang> updated")
            page.click(".hotspot-led")
            page.wait_for_timeout(150)
            check.check(page.locator("#ledTitle").inner_text() == "灯光", "Chinese: LED dialog title translated")
            check.check(page.locator(".preset-item .preset-name").first.inner_text() == "极光",
                        "Chinese: preset names translated")
            check.check(page.locator("#effectSeg button").first.inner_text() == "常亮",
                        "Chinese: effect segment translated")
            page.keyboard.press("Escape")
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(250)
            check.check(page.locator("#langSelect").input_value() == "zh-CN"
                        and page.locator("#revertBtn").inner_text() == "还原",
                        "language choice persists across reload")
            page.select_option("#langSelect", "zh-TW")
            wait_until(lambda: page.locator("#revertBtn").inner_text() == "還原")
            page.click(".hotspot-led")
            page.wait_for_timeout(150)
            check.check(page.locator("#ledTitle").inner_text() == "燈光",
                        "Traditional Chinese: dialog title translated")
            page.keyboard.press("Escape")
            page.select_option("#langSelect", "ja")
            wait_until(lambda: page.locator("#revertBtn").inner_text() == "元に戻す")
            check.check("ライブプレビュー" in page.locator("#liveLabel").inner_text(),
                        "Japanese: live preview label translated")
            page.select_option("#langSelect", "en")
            wait_until(lambda: page.locator("#revertBtn").inner_text() == "REVERT")
            check.check(page.locator("#ledTitle").inner_text() == "Lighting", "back to English")

            if screenshot:
                page.screenshot(path=screenshot)
                print(f"screenshot saved to {screenshot}")
            check.check(not console_errors, "no browser console errors" + (": %s" % console_errors if console_errors else ""))
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
        ctrl.shutdown()
        tmp.cleanup()

    print(f"UI SMOKE PASSED ({check.count} checks)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--screenshot", metavar="PATH", help="save a final screenshot")
    args = parser.parse_args()
    try:
        return run(args.screenshot)
    except AssertionError as exc:
        print(f"UI SMOKE FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())