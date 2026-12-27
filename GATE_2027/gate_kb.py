"""GATE 2027 Knowledge Base — Daily Official Source Crawler & Indexer.

Fetches official Tier-1 GATE sources, detects SHA-256 content changes,
indexes extracted text into a local SQLite FTS5 database (zero external
dependencies required), and writes GATE_2027/DAILY_DIGEST.md.

Optional enhancements if installed in active Python environment:
  - pypdf: extracts text from downloaded official PDFs (brochures, syllabi, PYQs)
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sqlite3
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "RAW_SNAPSHOTS"
PYQ_DIR = ROOT / "PYQ_DATABASE"
STATE_FILE = ROOT / "state.json"
DB_FILE = ROOT / "kb.sqlite"
DIGEST_FILE = ROOT / "DAILY_DIGEST.md"

for _d in (RAW, PYQ_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Tier-1 Official GATE 2027 Sources (IIT Madras)
SOURCES = [
    ("GATE 2027 Portal Home", "https://gate2027.iitm.ac.in/", "page"),
    ("GATE 2027 Information Brochure", "https://gate2027.iitm.ac.in/static/doc/IB/GATE2027-IB.pdf", "pdf"),
]

# Strict Tier-1 official domain allowlist
ALLOWED = re.compile(
    r"^https?://([\w-]+\.)*(gate\d{4}\.[\w-]+\.ac\.in|iitm\.ac\.in|gate\.iitm\.ac\.in)(/|$)",
    re.IGNORECASE,
)
MAX_PAGES = 60
UA = "gate-kb-personal-study-tool/1.0"


class _HTMLTextExtractor(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__()
        self.base_url = base_url
        self.links: list[str] = []
        self._parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in ("script", "style", "nav", "footer"):
            self._skip_depth += 1
        if tag_l == "a":
            for k, v in attrs:
                if k.lower() == "href" and v:
                    self.links.append(urljoin(self.base_url, v))

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in ("script", "style", "nav", "footer") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            txt = data.strip()
            if txt:
                self._parts.append(txt)

    def get_text(self) -> str:
        return re.sub(r"\n{3,}", "\n\n", "\n".join(self._parts))


def load_state() -> dict[str, str]:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(state: dict[str, str]) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read(), resp.headers.get("Content-Type", "")


def extract_pdf_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    reader = PdfReader(str(path))
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def chunk_text(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    out, i = [], 0
    while i < len(text):
        c = text[i : i + size].strip()
        if len(c) > 80:
            out.append(c)
        i += size - overlap
    return out


def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_FILE))
    conn.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS kb_chunks "
        "USING fts5(chunk_id UNINDEXED, source, label, fetched, year_tag, content)"
    )
    return conn


def index_chunks(conn: sqlite3.Connection, label: str, url: str, text: str, year_tag: str) -> int:
    chunks = chunk_text(text)
    if not chunks:
        return 0
    today = dt.date.today().isoformat()
    conn.execute("DELETE FROM kb_chunks WHERE source = ?", (url,))
    for idx, ch in enumerate(chunks):
        cid = sha256_bytes(f"{url}#{idx}".encode())[:32]
        conn.execute(
            "INSERT INTO kb_chunks (chunk_id, source, label, fetched, year_tag, content) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (cid, url, label, today, year_tag, ch),
        )
    conn.commit()
    return len(chunks)


def search_kb(query: str, year_tag: str | None = None, limit: int = 5) -> list[dict[str, str]]:
    if not DB_FILE.exists():
        return []
    conn = sqlite3.connect(str(DB_FILE))
    sql = "SELECT source, label, fetched, year_tag, content FROM kb_chunks WHERE kb_chunks MATCH ?"
    params: list[object] = [query]
    if year_tag:
        sql += " AND year_tag = ?"
        params.append(year_tag)
    sql += " ORDER BY rank LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [
        {"source": r[0], "label": r[1], "fetched": r[2], "year_tag": r[3], "content": r[4]}
        for r in rows
    ]


def process_url(
    conn: sqlite3.Connection, label: str, url: str, state: dict[str, str], changes: list[str]
) -> list[tuple[str, str]]:
    content, ctype = fetch(url)
    digest = sha256_bytes(content)
    prev = state.get(url)
    if prev == digest:
        return []

    state[url] = digest
    changes.append(f"{'NEW' if prev is None else 'CHANGED'}: {label} -> {url}")
    fname = re.sub(r"[^A-Za-z0-9._-]", "_", Path(url).name or "index.html")
    snap = RAW / f"{digest[:12]}_{fname}"
    snap.write_bytes(content)

    ym = re.search(r"20\d\d", url + label)
    year_tag = ym.group(0) if ym else "unknown"

    new_links: list[tuple[str, str]] = []
    if "pdf" in ctype.lower() or url.lower().endswith(".pdf"):
        text = extract_pdf_text(snap)
        if text:
            n = index_chunks(conn, label, url, text, year_tag)
            changes.append(f"   indexed {n} PDF chunks from {url}")
        else:
            changes.append(f"   saved PDF snapshot ({len(content)} bytes); install pypdf for text indexing")
    else:
        parser = _HTMLTextExtractor(url)
        parser.feed(content.decode("utf-8", errors="replace"))
        n = index_chunks(conn, label, url, parser.get_text(), year_tag)
        changes.append(f"   indexed {n} HTML chunks from {url}")
        host = "/".join(url.split("/")[:3])
        for link in parser.links:
            clean = link.split("#")[0]
            if ALLOWED.match(clean) and (clean.lower().endswith(".pdf") or clean.startswith(host)):
                new_links.append((f"Linked from {label}", clean))
    return new_links


def run() -> None:
    state = load_state()
    changes: list[str] = []
    conn = init_db()
    queue = [(l, u) for l, u, _ in SOURCES]
    seen: set[str] = set()

    while queue and len(seen) < MAX_PAGES:
        label, url = queue.pop(0)
        if url in seen or not ALLOWED.match(url):
            continue
        seen.add(url)
        try:
            for lbl, link in process_url(conn, label, url, state, changes):
                if link not in seen:
                    queue.append((lbl, link))
        except Exception as exc:
            changes.append(f"ERROR fetching {url}: {exc}")

    conn.close()
    save_state(state)

    today = dt.date.today().isoformat()
    body = "\n".join(f"- {c}" for c in changes) if changes else "- No changes detected on official sources."
    DIGEST_FILE.write_text(f"# GATE 2027 Daily Digest — {today}\n\n{body}\n", encoding="utf-8")
    print(body)


if __name__ == "__main__":
    run()
