from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
from html.parser import HTMLParser
import re
import sqlite3
import subprocess
from pathlib import Path
from typing import Iterable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen
import zipfile


SUPPORTED_SUFFIXES = {".txt", ".md", ".html", ".htm", ".pdf", ".epub"}
WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_'/-]{1,48}")
STOP_WORDS = set(
    "about after also any are because before can could did does doing have how into just "
    "know like many more much need only please should some such tell than that the their "
    "them then there these they things this those use using want was were what when where "
    "which who why will with would you your and for from not but it its".split()
)


def keywords(text: str) -> list[str]:
    return list(dict.fromkeys(
        word for word in WORD_RE.findall(text.casefold()) if word not in STOP_WORDS
    ))


def retrieval_queries(question: str, history: list[dict]) -> tuple[str, list[str]]:
    terms = keywords(question)
    referring = re.search(r"\b(?:it|that|those|them|instead|the same)\b", question, re.I)
    if referring and len(terms) <= 5:
        for item in reversed(history):
            previous = item.get("content")
            if item.get("role") == "user" and isinstance(previous, str):
                topic = keywords(previous[:8_000])
                if len(topic) >= 2:
                    terms = list(dict.fromkeys(topic[:5] + terms))
                    break
    manual_query = " ".join(terms[:16])
    archive_queries = [" ".join(terms[:6]), " ".join(terms[:3])]
    return manual_query, list(dict.fromkeys(query for query in archive_queries if query))


@dataclass(frozen=True)
class SearchHit:
    source: str
    title: str
    text: str
    score: float = 0.0


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "svg", "noscript"}:
            self._ignored += 1
        elif tag in {"p", "div", "section", "article", "li", "br", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "svg", "noscript"} and self._ignored:
            self._ignored -= 1
        elif tag in {"p", "div", "section", "article", "li", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._ignored:
            self.parts.append(data)

    def text(self) -> str:
        raw = " ".join(self.parts)
        raw = re.sub(r"[ \t\r\f\v]+", " ", raw)
        raw = re.sub(r" *\n *", "\n", raw)
        return re.sub(r"\n{3,}", "\n\n", raw).strip()


class _LinkExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if href:
            self.links.append(href)


def html_to_text(value: str) -> str:
    parser = _TextExtractor()
    parser.feed(value)
    return parser.text()


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix in {".html", ".htm"}:
        return html_to_text(path.read_text(encoding="utf-8", errors="replace"))
    if suffix == ".pdf":
        result = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"],
            check=True,
            capture_output=True,
            text=True,
            errors="replace",
        )
        return result.stdout
    if suffix == ".epub":
        pieces: list[str] = []
        with zipfile.ZipFile(path) as archive:
            for name in sorted(archive.namelist()):
                if Path(name).suffix.lower() not in {".html", ".htm", ".xhtml"}:
                    continue
                raw = archive.read(name).decode("utf-8", errors="replace")
                pieces.append(html_to_text(raw))
        return "\n\n".join(pieces)
    raise ValueError(f"Unsupported file type: {path}")


def chunk_text(text: str, target: int = 1_400, overlap: int = 180) -> list[str]:
    cleaned = re.sub(r"[ \t]+", " ", text.replace("\x00", " "))
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if not cleaned:
        return []
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", cleaned) if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(paragraph) > target * 2:
            words = paragraph.split()
            paragraph_parts: list[str] = []
            part = ""
            for word in words:
                candidate = f"{part} {word}".strip()
                if part and len(candidate) > target:
                    paragraph_parts.append(part)
                    part = word
                else:
                    part = candidate
            if part:
                paragraph_parts.append(part)
        else:
            paragraph_parts = [paragraph]

        for piece in paragraph_parts:
            candidate = f"{current}\n\n{piece}".strip()
            if current and len(candidate) > target:
                chunks.append(current)
                tail = current[-overlap:] if overlap else ""
                current = f"{tail} {piece}".strip()
            else:
                current = candidate
    if current:
        chunks.append(current)
    return chunks


class KnowledgeIndex:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path, timeout=30, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.ensure_schema()

    def ensure_schema(self) -> None:
        self.connection.executescript(
            """
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY,
                path TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                indexed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(
                document_id UNINDEXED,
                ordinal UNINDEXED,
                title,
                source UNINDEXED,
                content,
                tokenize='porter unicode61'
            );
            """
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def count(self) -> int:
        row = self.connection.execute("SELECT count(*) AS value FROM chunks").fetchone()
        return int(row["value"])

    def index_file(self, path: Path, root: Path | None = None) -> tuple[int, bool]:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        source = str(path.relative_to(root)) if root else str(path)
        title = path.stem.replace("_", " ").replace("-", " ").strip() or path.name
        existing = self.connection.execute(
            "SELECT id, sha256 FROM documents WHERE path = ?", (source,)
        ).fetchone()
        if existing and existing["sha256"] == digest:
            return 0, False

        text = extract_text(path)
        chunks = chunk_text(text)
        with self.connection:
            if existing:
                document_id = int(existing["id"])
                self.connection.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
                self.connection.execute(
                    "UPDATE documents SET title=?, sha256=?, indexed_at=CURRENT_TIMESTAMP WHERE id=?",
                    (title, digest, document_id),
                )
            else:
                cursor = self.connection.execute(
                    "INSERT INTO documents(path, title, sha256) VALUES (?, ?, ?)",
                    (source, title, digest),
                )
                document_id = int(cursor.lastrowid)
            self.connection.executemany(
                "INSERT INTO chunks(document_id, ordinal, title, source, content) VALUES (?, ?, ?, ?, ?)",
                ((document_id, ordinal, title, source, value) for ordinal, value in enumerate(chunks)),
            )
        return len(chunks), True

    def index_tree(self, root: Path) -> dict[str, int]:
        files = 0
        updated = 0
        chunks = 0
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in SUPPORTED_SUFFIXES:
                continue
            files += 1
            try:
                count, changed = self.index_file(path, root)
            except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
                print(f"warning: could not index {path}: {error}")
                continue
            chunks += count
            updated += int(changed)
        return {"files": files, "updated": updated, "new_chunks": chunks, "total_chunks": self.count()}

    def search(self, query: str, limit: int = 8) -> list[SearchHit]:
        tokens = keywords(query)[:16]
        if not tokens:
            return []
        expression = " OR ".join(f'"{token.replace(chr(34), "")}"' for token in tokens)
        rows = self.connection.execute(
            """
            SELECT source, title,
                   content AS excerpt,
                   bm25(chunks, 0.0, 0.0, 2.0, 0.0, 1.0) AS score
            FROM chunks
            WHERE chunks MATCH ?
            ORDER BY score
            LIMIT ?
            """,
            (expression, max(1, min(limit, 30))),
        ).fetchall()
        return [
            SearchHit(
                source=str(row["source"]),
                title=str(row["title"]),
                text=str(row["excerpt"]),
                score=float(row["score"]),
            )
            for row in rows
        ]


class KiwixClient:
    """Small, local-only bridge that turns Kiwix results into answer context."""

    def __init__(self, base_url: str, timeout: float = 8.0) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        parsed = urlparse(self.base_url)
        if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Kiwix URL must be a local service")

    def _get(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": "AIFEOW/0.1"})
        with urlopen(request, timeout=self.timeout) as response:
            return response.read(1_500_000).decode("utf-8", errors="replace")

    def search(self, query: str, limit: int = 3) -> list[SearchHit]:
        params = urlencode({"pattern": query, "books.filter.lang": "eng", "pageLength": 12})
        search_url = urljoin(self.base_url, f"search?{params}")
        html = self._get(search_url)
        parser = _LinkExtractor()
        parser.feed(html)
        candidates: list[str] = []
        for href in parser.links:
            absolute = urljoin(self.base_url, href)
            parsed = urlparse(absolute)
            if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
                continue
            if not parsed.path.startswith("/content/") or parsed.path.count("/") < 3 or absolute in candidates:
                continue
            candidates.append(absolute)
            if len(candidates) >= limit:
                break

        hits: list[SearchHit] = []
        query_terms = set(keywords(query))
        for url in candidates:
            try:
                page = self._get(url)
            except OSError:
                continue
            text = html_to_text(page)
            if not text:
                continue
            title_match = re.search(r"<title[^>]*>(.*?)</title>", page, flags=re.I | re.S)
            title = html_to_text(title_match.group(1)) if title_match else urlparse(url).path.rsplit("/", 1)[-1]
            passages = chunk_text(text, target=1_050)
            if not passages:
                continue
            excerpt = max(passages, key=lambda passage: len(query_terms.intersection(keywords(passage))))
            hits.append(SearchHit(source=url, title=title, text=excerpt[:1_250]))
        return hits


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the local AIFEOW knowledge index")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    index = KnowledgeIndex(args.db)
    try:
        print(index.index_tree(args.root))
    finally:
        index.close()


if __name__ == "__main__":
    main()
