import asyncio
import os
import sys
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.blocks.frontend_blocks import FrontendQualityScoreBlock, FrontendQualityScoreInput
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
    print("--- 1. AUDITING QUALITY SCORES ---")
    scorer = FrontendQualityScoreBlock()

    # Project 1
    p1_files = [r"D:\New folder (3)\portfolio\project 1\apps\admin\index.html"]
    p1_res = await scorer.run(FrontendQualityScoreInput(file_paths=p1_files, project_name="Project 1 (QueueNow Admin)"))
    print(f"Project 1 Score: {p1_res.score}/100 ({p1_res.grade})")
    print("P1 Findings:", p1_res.findings)

    # Project 2
    p2_files = [r"D:\New folder (3)\portfolio\project 2\apps\admin\index.html"]
    p2_res = await scorer.run(FrontendQualityScoreInput(file_paths=p2_files, project_name="Project 2 (SplitSmart Admin)"))
    print(f"Project 2 Score: {p2_res.score}/100 ({p2_res.grade})")
    print("P2 Findings:", p2_res.findings)

    # Project 3
    p3_files = [
        r"D:\New folder (3)\portfolio\project 3\apps\web\src\pages\Dashboard.tsx",
        r"D:\New folder (3)\portfolio\project 3\apps\web\src\tokens.css",
        r"D:\New folder (3)\portfolio\project 3\apps\web\index.html",
    ]
    p3_res = await scorer.run(FrontendQualityScoreInput(file_paths=p3_files, project_name="Project 3 (SnapAudit Web)"))
    print(f"Project 3 Score: {p3_res.score}/100 ({p3_res.grade})")
    print("P3 Findings:", p3_res.findings)

    print("\n--- 2. CAPTURING PLAYWRIGHT SCREENSHOTS ---")
    p3_server = start_static_server(r"D:\New folder (3)\portfolio\project 3\apps\web\dist", 9411)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME_PATH, headless=True)
        
        # P1
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto(f"file:///{p1_files[0].replace(os.sep, '/')}", wait_until="networkidle")
        await page.screenshot(path=str(ARTIFACT_DIR / "initial_p1_desktop.png"), full_page=True)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.screenshot(path=str(ARTIFACT_DIR / "initial_p1_mobile.png"), full_page=True)
        await page.close()
        print("Captured P1 screenshots.")

        # P2
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto(f"file:///{p2_files[0].replace(os.sep, '/')}", wait_until="networkidle")
        await page.screenshot(path=str(ARTIFACT_DIR / "initial_p2_desktop.png"), full_page=True)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.screenshot(path=str(ARTIFACT_DIR / "initial_p2_mobile.png"), full_page=True)
        await page.close()
        print("Captured P2 screenshots.")

        # P3
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto("http://127.0.0.1:9411/index.html", wait_until="networkidle")
        await page.screenshot(path=str(ARTIFACT_DIR / "initial_p3_desktop.png"), full_page=True)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.screenshot(path=str(ARTIFACT_DIR / "initial_p3_mobile.png"), full_page=True)
        await page.close()
        print("Captured P3 screenshots.")

        await browser.close()

    p3_server.shutdown()
    print("Done audit & initial capture.")

if __name__ == "__main__":
    asyncio.run(main())
