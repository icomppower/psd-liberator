"""Record a ~40 s screen demo of the PSD Liberator web app.

Usage: python scripts/record_demo.py [URL] [OUT_DIR]
Writes a single .webm into OUT_DIR (default: build/demo_raw) and prints its path.
Needs: pip install playwright && python -m playwright install chromium
"""
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://icomppower.github.io/psd-liberator/"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "build/demo_raw")
SIZE = {"width": 1280, "height": 800}


def smooth_scroll(page, target_y, ms=1600):
    """Ease the window to target_y over ms milliseconds so a viewer can follow."""
    page.evaluate(
        """([y, ms]) => new Promise(done => {
            const y0 = scrollY, dy = y - y0, t0 = performance.now();
            const step = t => {
                const k = Math.min(1, (t - t0) / ms), e = k < .5 ? 2*k*k : 1 - (-2*k + 2)**2 / 2;
                scrollTo(0, y0 + dy * e);
                k < 1 ? requestAnimationFrame(step) : done();
            };
            requestAnimationFrame(step);
        })""",
        [target_y, ms],
    )


def scroll_to(page, selector, ms=1600, offset=80):
    y = page.evaluate(
        "([s, o]) => Math.max(0, document.querySelector(s).getBoundingClientRect().top + scrollY - o)",
        [selector, offset],
    )
    smooth_scroll(page, y, ms)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chromium")  # full Chromium build, not the headless shell
        ctx = browser.new_context(
            viewport=SIZE, record_video_dir=str(OUT), record_video_size=SIZE,
            accept_downloads=True, device_scale_factor=1,
        )
        page = ctx.new_page()
        page.goto(URL, wait_until="networkidle")

        page.wait_for_timeout(3000)                      # hero: "Your files are yours."

        scroll_to(page, "#drop", ms=2600, offset=140)             # drop zone
        page.wait_for_timeout(1500)

        demo = page.locator("#demoBtn")
        demo.hover(); page.wait_for_timeout(500)
        demo.click()
        page.wait_for_function("window.__results && window.__results.length >= 1", timeout=60000)
        page.wait_for_timeout(400)

        scroll_to(page, "#results .result", ms=2400, offset=40)   # preview + layer tree
        page.wait_for_timeout(3000)

        ora = page.locator('#results [data-act="ora"]').first
        ora.hover(); page.wait_for_timeout(700)
        with page.expect_download() as d:
            ora.click()
        d.value.cancel()
        page.wait_for_timeout(1500)

        zipb = page.locator('#results [data-act="zip"]').first
        zipb.hover(); page.wait_for_timeout(500)
        with page.expect_download() as d:
            zipb.click()
        d.value.cancel()
        page.wait_for_timeout(1500)

        scroll_to(page, "h2:nth-of-type(1)", ms=3600, offset=30)   # What you get
        page.wait_for_timeout(2000)
        scroll_to(page, "table", ms=3600, offset=120)               # What comes across
        page.wait_for_timeout(2000)

        page.wait_for_timeout(500)
        video = page.video
        ctx.close()                                      # flushes the .webm
        browser.close()
        print(video.path())


if __name__ == "__main__":
    main()
