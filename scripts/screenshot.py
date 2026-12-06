"""Capture UI screenshots for visual verification.

    .venv\\Scripts\\python scripts\\screenshot.py

Requires a running server and Playwright using the system Edge install.
"""

from __future__ import annotations

import sys
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path("data/screenshots")
OUT.mkdir(parents=True, exist_ok=True)


def latest_run_id() -> str | None:
    projects = httpx.get(f"{BASE}/api/projects", timeout=5).json()
    for project in projects:
        latest = project.get("latest_run")
        if latest:
            return latest["id"]
    return None


def main() -> None:
    run_id = latest_run_id()
    print("run", run_id)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)

        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(f"{BASE}/", wait_until="domcontentloaded")
        page.wait_for_timeout(2600)
        page.screenshot(path=str(OUT / "ui-graph.png"))

        page.get_by_role("button", name="Product mockup").click()
        page.wait_for_timeout(1600)
        page.screenshot(path=str(OUT / "ui-mockup.png"))

        page.get_by_role("button", name="Architecture graph").click()
        page.wait_for_timeout(400)
        page.locator("button", has_text="Three Business Design Proposals").first.click()
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUT / "ui-inspector.png"))

        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="New project").click()
        page.wait_for_timeout(600)
        page.screenshot(path=str(OUT / "ui-intake.png"))

        mobile = browser.new_page(viewport={"width": 390, "height": 844})
        mobile.goto(f"{BASE}/", wait_until="domcontentloaded")
        mobile.wait_for_timeout(2200)
        mobile.screenshot(path=str(OUT / "ui-mobile.png"))

        if run_id:
            demo = browser.new_page(viewport={"width": 1280, "height": 860})
            demo.goto(f"{BASE}/api/runs/{run_id}/preview", wait_until="domcontentloaded")
            demo.wait_for_timeout(900)
            demo.screenshot(path=str(OUT / "demo-console.png"))
            demo.locator("tbody tr").first.click()
            demo.wait_for_timeout(500)
            demo.screenshot(path=str(OUT / "demo-drawer.png"))

        browser.close()
    print("saved", sorted(path.name for path in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
