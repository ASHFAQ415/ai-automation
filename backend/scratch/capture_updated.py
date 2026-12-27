import asyncio
import os
import sys
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playwright.async_api import async_playwright

ARTIFACT_DIR = Path(r"C:\Users\MOHD ASHFAQ\.gemini\antigravity\brain\e6730cb6-5bb0-480e-921d-f2579a122164")
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

def start_static_server(directory: str, port: int):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=directory, **kwargs)
        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server

async def main():
    p1_file = r"D:\New folder (3)\portfolio\project 1\apps\admin\index.html"
    p2_file = r"D:\New folder (3)\portfolio\project 2\apps\admin\index.html"
    p3_server = start_static_server(r"D:\New folder (3)\portfolio\project 3\apps\web\dist", 9412)

    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME_PATH, headless=True)

        # 1. Project 1 Updated
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto(f"file:///{p1_file.replace(os.sep, '/')}", wait_until="networkidle")
        await page.screenshot(path=str(ARTIFACT_DIR / "updated_p1_desktop.png"), full_page=True)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.screenshot(path=str(ARTIFACT_DIR / "updated_p1_mobile.png"), full_page=True)
        await page.close()
        print("Captured updated P1 screenshots.")

        # 2. Project 2 Updated
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto(f"file:///{p2_file.replace(os.sep, '/')}", wait_until="networkidle")
        await page.screenshot(path=str(ARTIFACT_DIR / "updated_p2_desktop.png"), full_page=True)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.screenshot(path=str(ARTIFACT_DIR / "updated_p2_mobile.png"), full_page=True)
        await page.close()
        print("Captured updated P2 screenshots.")

        # 3. Project 3 Updated
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto("http://127.0.0.1:9412/index.html", wait_until="networkidle")
        await page.screenshot(path=str(ARTIFACT_DIR / "updated_p3_desktop.png"), full_page=True)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.screenshot(path=str(ARTIFACT_DIR / "updated_p3_mobile.png"), full_page=True)
        await page.close()
        print("Captured updated P3 screenshots.")

        await browser.close()

    p3_server.shutdown()
    print("Done updated captures.")

if __name__ == "__main__":
    asyncio.run(main())
