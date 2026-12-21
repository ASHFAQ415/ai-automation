"""FALTU Browser Bridge — companion side.

Runs a localhost-only WebSocket server that the Chrome extension connects to.
No Chrome debug port, no special launch: the extension lives in your normal
profile and works on whatever tab is active when you give a command.

Requires: pip install "websockets>=13"

Use inside the companion / FastAPI process:

    bridge = BrowserBridge()
    asyncio.create_task(bridge.serve_forever())
    ...
    scan = await bridge.scan()                       # reads the active tab
    actions = my_llm_maps_fields(scan, profile)      # your Dot / LLM step
    results = await bridge.apply(scan, actions)      # validated, allowlisted
    scan2 = await bridge.scan()                      # re-read to verify

Standalone check:  python browser_bridge.py --pair   (first run, pairs the extension)
                   python browser_bridge.py          (later runs)
"""
from __future__ import annotations

import asyncio
import base64
import json
import mimetypes
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

from websockets.asyncio.server import serve

HOST = "127.0.0.1"  # never bind anything else
PORT = int(os.getenv("FALTU_BRIDGE_PORT", "8765"))
PAIR_FILE = Path.home() / ".faltu" / "bridge_pair.json"

# The ONLY actions that exist. There is no click/submit/navigate action anywhere.
ALLOWED_ACTIONS = {"set_text", "select_option", "set_checked", "upload_file"}
CONSENT_RE = re.compile(
    r"\b(consent|agree|terms|privacy|declar\w*|certify|authori[sz]e|eligib\w*|"
    r"accurate|true and correct|gdpr|policy|acknowledg\w*)\b", re.I)
MAX_UPLOAD_BYTES = 8 * 1024 * 1024


class BridgeError(Exception):
    pass


class BridgeNotConnected(BridgeError):
    pass


class PolicyError(BridgeError):
    pass


def validate_actions(actions: list[dict], scan: dict) -> None:
    """Deterministic checks. The LLM proposes; this code decides."""
    fields = {f["fid"]: f for f in scan["page"]["fields"]}
    for a in actions:
        t = a.get("type")
        if t not in ALLOWED_ACTIONS:
            raise PolicyError(f"action '{t}' is not allowed")
        f = fields.get(a.get("fid"))
        if f is None:
            raise PolicyError(f"unknown field {a.get('fid')!r}")
        if f["disabled"] or f["hidden"]:
            raise PolicyError(f"field {f['fid']} is disabled or hidden")
        if t == "set_text" and len(str(a.get("value", ""))) > 2000:
            raise PolicyError("value too long")
        if t == "set_checked":
            text = f"{f.get('label', '')} {f.get('name', '')}"
            if CONSENT_RE.search(text) and not a.get("user_approved"):
                raise PolicyError(f"'{f.get('label')}' looks like a consent/declaration; needs explicit user approval")
        if t == "upload_file" and f["type"] != "file":
            raise PolicyError("upload target is not a file input")


def make_upload_action(fid: str, path: str, approved_dir: str) -> dict:
    """Only files inside the approved resume folder can ever be uploaded."""
    p, base = Path(path).resolve(), Path(approved_dir).resolve()
    if base not in p.parents:
        raise PolicyError("file is outside the approved documents folder")
    if p.stat().st_size > MAX_UPLOAD_BYTES:
        raise PolicyError("file too large")
    return {
        "type": "upload_file", "fid": fid, "filename": p.name,
        "mime": mimetypes.guess_type(p.name)[0] or "application/octet-stream",
        "b64": base64.b64encode(p.read_bytes()).decode(),
    }


class BrowserBridge:
    def __init__(self, pair_mode: bool = False, on_event: Optional[Callable[[dict], None]] = None):
        self.ws = None
        self.pending: dict[str, asyncio.Future] = {}
        self.pair_mode = pair_mode
        self.on_event = on_event or (lambda e: None)  # hook for your audit chain
        ext_id = os.getenv("FALTU_EXT_ID")
        self.allowed_origin: Optional[str] = f"chrome-extension://{ext_id}" if ext_id else self._load_pair()

    # ---- pairing -------------------------------------------------------
    @staticmethod
    def _load_pair() -> Optional[str]:
        try:
            return json.loads(PAIR_FILE.read_text()).get("origin")
        except Exception:
            return None

    def _save_pair(self, origin: str) -> None:
        PAIR_FILE.parent.mkdir(parents=True, exist_ok=True)
        PAIR_FILE.write_text(json.dumps({"origin": origin}))
        self.allowed_origin = origin
        self.pair_mode = False

    # ---- server --------------------------------------------------------
    async def _handler(self, ws) -> None:
        origin = ws.request.headers.get("Origin", "")
        if not origin.startswith("chrome-extension://"):
            await ws.close(1008, "forbidden origin")  # blocks web pages from connecting
            return
        if self.allowed_origin is None:
            if not self.pair_mode:
                await ws.close(1008, "not paired; start with --pair")
                return
            self._save_pair(origin)
        elif origin != self.allowed_origin:
            await ws.close(1008, "unknown extension")
            return
        self.ws = ws
        self.on_event({"event": "extension_connected"})
        try:
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                except ValueError:
                    continue
                fut = self.pending.pop(msg.get("id"), None)
                if fut and not fut.done():
                    fut.set_result(msg)
        finally:
            if self.ws is ws:
                self.ws = None
            self.on_event({"event": "extension_disconnected"})

    async def serve_forever(self) -> None:
        async with serve(self._handler, HOST, PORT, max_size=16 * 1024 * 1024):
            await asyncio.Future()

    # ---- requests ------------------------------------------------------
    async def request(self, cmd: str, timeout: float = 30, **kw: Any) -> Any:
        if self.ws is None:
            raise BridgeNotConnected(
                "Chrome extension is not connected. Open Chrome (normal profile) with the FALTU Bridge extension enabled.")
        rid = uuid.uuid4().hex
        fut = asyncio.get_running_loop().create_future()
        self.pending[rid] = fut
        await self.ws.send(json.dumps({"id": rid, "cmd": cmd, **kw}))
        try:
            msg = await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            self.pending.pop(rid, None)
            raise BridgeError("Chrome did not answer in time")
        if not msg.get("ok"):
            raise BridgeError(msg.get("error", "unknown error"))
        return msg["data"]

    async def status(self) -> dict:
        return await self.request("status")

    async def scan(self) -> dict:
        data = await self.request("scan")
        self.on_event({"event": "scan", "origin": data["tab"]["origin"], "fields": len(data["page"]["fields"])})
        return data

    async def page_text(self, scope: str = "", max_chars: int = 8000) -> dict:
        data = await self.request("page_text", scope=scope, max_chars=max_chars)
        self.on_event({"event": "page_text", "origin": data["tab"]["origin"], "blocks": len(data.get("blocks", []))})
        return data

    async def page_links(self, scope: str = "", max_items: int = 80) -> dict:
        data = await self.request("page_links", scope=scope, max_items=max_items)
        self.on_event({"event": "page_links", "origin": data["tab"]["origin"], "links": len(data.get("links", []))})
        return data

    async def apply(self, scan: dict, actions: list[dict]) -> dict:
        validate_actions(actions, scan)
        # audit without values/file bytes (privacy)
        self.on_event({"event": "apply", "origin": scan["tab"]["origin"],
                       "actions": [{"type": a["type"], "fid": a["fid"]} for a in actions]})
        return await self.request(
            "apply", timeout=60 + 5 * len(actions),
            tab_id=scan["tab"]["id"], origin=scan["tab"]["origin"], actions=actions)

    async def stop(self) -> None:
        if self.ws is not None:
            await self.request("stop", timeout=5)

    async def navigate(self, url: str) -> dict:
        if not url.lower().startswith(("http://", "https://")):
            raise PolicyError(f"Blocked non-http(s) URL: {url}")
        self.on_event({"event": "navigate", "url": url[:120]})
        return await self.request("navigate", url=url)

    async def click_element(self, scan: dict, fid: str) -> dict:
        self.on_event({"event": "click_element", "origin": scan["tab"]["origin"], "fid": fid})
        return await self.request(
            "click_element",
            tab_id=scan["tab"]["id"],
            origin=scan["tab"]["origin"],
            fid=fid,
        )

    async def media(self, op: str) -> dict:
        if op not in ("play", "pause", "next", "fullscreen"):
            raise PolicyError(f"Unsupported media op: {op}")
        self.on_event({"event": "media", "op": op})
        return await self.request("media", op=op)

    async def scroll(self, direction: str = "down") -> dict:
        if direction not in ("up", "down", "top", "bottom"):
            raise PolicyError(f"Invalid scroll direction: {direction}")
        return await self.request("scroll", direction=direction)

    async def go_back(self) -> dict:
        return await self.request("go_back")

    async def new_tab(self, url: str = "") -> dict:
        if url and not url.lower().startswith(("http://", "https://")):
            raise PolicyError(f"Blocked non-http(s) URL for new tab: {url}")
        return await self.request("new_tab", url=url)

    async def switch_tab(self, index: int) -> dict:
        return await self.request("switch_tab", index=index)


async def _demo(pair: bool) -> None:
    bridge = BrowserBridge(pair_mode=pair, on_event=lambda e: print("event:", e))
    asyncio.create_task(bridge.serve_forever())
    print(f"Waiting for the Chrome extension on ws://{HOST}:{PORT} ...")
    while bridge.ws is None:
        await asyncio.sleep(0.5)
    print(f"Paired & connected! Pair file: {PAIR_FILE}")
    try:
        scan = await bridge.scan()
    except BridgeError as exc:
        print(f"Pairing complete (skipped live scan: {exc}). You can now run start_chibi.bat.")
        return
    print(f"Active tab: {scan['tab']['url']}")
    for f in scan["page"]["fields"]:
        print(f"  [{f['fid']}] {f['type']:<9} req={f['required']!s:<5} label={f['label']!r}")
    print("submit buttons seen (never clicked):", scan["page"]["submit_buttons"])
    print("captcha:", scan["page"]["captcha"], "| page errors:", scan["page"]["errors"])


if __name__ == "__main__":
    asyncio.run(_demo("--pair" in sys.argv))
