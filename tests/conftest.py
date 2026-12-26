"""Small throwaway files and an offline embedder. No test calls an outside service."""
import hashlib

import pymupdf
import pytest

from src import config
from src.ingest import KnowledgeBase
from src.search import tokenize


class FakeEmbedder:
    """Counts words into fixed slots: enough to test storage and filtering, not search quality."""
    dims, name = 64, "fake"

    def __init__(self):
        self.fail = False

    def _vector(self, text):
        vector = [0.01] * self.dims
        for word in tokenize(text):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dims] += 1
        return vector

    def embed_chunks(self, texts):
        if self.fail:
            raise ConnectionError("embedding service is down")
        return [self._vector(t) for t in texts]

    def embed_question(self, text):
        return self._vector(text)

    def known(self, text):
        return self._vector(text)


@pytest.fixture(autouse=True)
def own_traces(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "TRACES", tmp_path / "traces.jsonl")       # tests never write to the real record


@pytest.fixture
def embedder():
    return FakeEmbedder()


@pytest.fixture
def open_kb(tmp_path, embedder):
    opened = []

    def build():
        for kb in opened:
            kb.close()
        opened.append(KnowledgeBase(tmp_path / "storage", tmp_path / "parsed", embedder))
        return opened[-1]

    yield build
    for kb in opened:
        kb.close()


@pytest.fixture
def kb(open_kb):
    return open_kb()


def header(doc_id="rate-card", version="1", effective="2026-01-01", category="pricing", title="Rate Card"):
    return (f"Document ID: {doc_id}\nTitle: {title}\nCategory: {category}\n"
            f"Version: {version}\nEffective date: {effective}\n\n")


def rate_card(version="1", effective="2026-01-01", growth="$3,500") -> bytes:
    return (header(version=version, effective=effective) + f"""# Monthly plans

| Plan | Monthly price | Setup fee | Minimum term |
|---|---|---|---|
| Starter Retainer | $1,500 | $500 | 3 months |
| Growth Retainer | {growth} | $1,000 | 6 months |
""").encode()


def pdf(pages: list[list[tuple]], table_on: int | None = None) -> bytes:
    """Each page is a list of (y, size, text) or (y, size, text, font)."""
    document = pymupdf.open()
    for number, lines in enumerate(pages, start=1):
        page = document.new_page()
        for y, size, text, *font in lines:
            page.insert_text((60, y), text, fontsize=size, fontname=font[0] if font else "helv")
        if number == table_on:
            draw_table(page, [["Plan", "Monthly price"], ["Growth Retainer", "$3,500"], ["Scale Retainer", "$7,000"]])
    return document.tobytes()


def draw_table(page, rows, top=300):
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            box = pymupdf.Rect(60 + c * 160, top + r * 26, 220 + c * 160, top + 26 + r * 26)
            page.draw_rect(box)
            page.insert_text((box.x0 + 6, box.y0 + 17), cell, fontsize=10)
