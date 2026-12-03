"""End-to-end UI checks. pip install playwright; python -m playwright install chromium."""

import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(
        [sys.executable, "-m", "waitress", f"--listen=127.0.0.1:{port}", "app:app"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(url + "/healthz", timeout=1).close()
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("Server did not start")
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
            errors = []
            page = browser.new_page(
                viewport={"width": 1440, "height": 1100}, reduced_motion="reduce"
            )
            page.on("pageerror", lambda err: errors.append(str(err)))

            def console_listener(msg):
                if msg.type == "error":
                    errors.append(msg.text)

            page.on("console", console_listener)
            page.goto(url)
            page.locator("#run").click()
            page.locator("#results").wait_for(state="visible")
            assert page.locator(".metric-card").count() == 2
            assert page.locator(".cell").count() == 16
            page.locator("#next").click()
            assert page.locator("#step-count").inner_text().startswith("1 /")
            page.locator("#reveal").check()
            assert page.locator(".tile-content.gold").count() == 1
            page.locator("#play").click()
            expect(page.locator("#step-count")).not_to_have_text(re.compile(r"^1 /"))
            page.locator("#episode").select_option("2")
            assert page.locator("#play").inner_text() == "Reproduzir"
            page.locator("[data-agent=reactive]").click()
            with page.expect_download() as download:
                page.locator("#json").click()
            assert download.value.suggested_filename.endswith(".json")
            page.locator("[data-agent=logic]").click()
            page.locator("#episode").select_option("3")
            page.locator("#next").click()
            output = Path(os.getenv("SCREENSHOT_DIR", str(ROOT / "results" / "screens")))
            output.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(output / "desktop.png"), full_page=True)
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.screenshot(path=str(output / "mobile.png"), full_page=True)
            page.locator("[name=grid_size]").select_option("8")
            page.locator("[name=episodes]").fill("2")
            page.locator("#run").click()
            page.locator("#results").wait_for(state="visible")
            assert page.locator(".cell").count() == 64
            assert not errors, errors
            # The intentional HTTP 503 below emits an expected network console error.
            page.remove_listener("console", console_listener)
            page.route(
                "**/api/simulate",
                lambda route: route.fulfill(
                    status=503,
                    content_type="application/json",
                    body='{"error":"Indisponível para teste"}',
                ),
            )
            page.locator("#run").click()
            page.locator("#status.error").wait_for(state="visible")
            assert page.locator("#run").is_enabled()
            assert not errors, errors
            browser.close()
            print(
                "Browser checks passed: replay, controls, exports, responsive grid, error recovery, no console errors."
            )
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    main()
