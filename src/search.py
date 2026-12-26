"""The two search indexes: Qdrant for meaning, BM25 for exact words.

Both take the list of allowed revisions from the registry and return (chunk_id, score) pairs.
"""
import hashlib
import re
import sqlite3
import uuid
from array import array
from contextlib import closing
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models
from rank_bm25 import BM25Okapi

from . import config
from .gemini import Gemini, ServiceError
from .schemas import Chunk

STOPWORDS = set("a an and are as at be by can do does for from how i in is it my of on or our "
                "that the their this to was we what when which who will with you your".split())


class EmbeddingCache:
    """Vectors already paid for. The free tier allows 1,000 embeddings a day and every passage and
    question counts as one. Keys are hashes, so no document or question text is kept here."""

    def __init__(self, path: Path):
        self.path = path

    def _open(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("CREATE TABLE IF NOT EXISTS vectors (key TEXT PRIMARY KEY, vector BLOB)")
        return closing(db)

    def get(self, keys: list[str]) -> dict[str, list[float]]:
        with self._open() as db:
            rows = [db.execute("SELECT key, vector FROM vectors WHERE key = ?", (key,)).fetchone() for key in keys]
        return {row[0]: array("f", row[1]).tolist() for row in rows if row}

    def put(self, vectors: dict[str, list[float]]):
        with self._open() as db, db:
            db.executemany("INSERT OR REPLACE INTO vectors VALUES (?, ?)",
                           [(key, array("f", vector).tobytes()) for key, vector in vectors.items()])


class GeminiEmbedder(Gemini):
    service = "embedding service"
    dims = config.EMBEDDING_DIMS
    name = config.EMBEDDING_MODEL
    batch_size = 50

    def __init__(self, cache: Path = config.EMBEDDING_CACHE):
        super().__init__()
        self.cache = EmbeddingCache(cache)

    def embed_chunks(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), self.batch_size):
            vectors += self._embed(texts[start:start + self.batch_size], "RETRIEVAL_DOCUMENT")
        return vectors

    def embed_question(self, text: str) -> list[float]:
        return self._embed([text], "RETRIEVAL_QUERY")[0]

    def known(self, text: str) -> list[float] | None:
        """The vector of a passage if it was embedded before. Never asks the service."""
        return next(iter(self.cache.get([self._key(text, "RETRIEVAL_DOCUMENT")]).values()), None)

    def _key(self, text: str, task: str) -> str:
        return hashlib.sha256(f"{self.name}|{self.dims}|{task}|{text}".encode()).hexdigest()

    def _embed(self, texts: list[str], task: str) -> list[list[float]]:
        """Asks the service only for texts it has not embedded before."""
        keys = [self._key(text, task) for text in texts]
        known = self.cache.get(keys)
        missing = {key: text for key, text in zip(keys, texts) if key not in known}
        if missing:
            fresh = dict(zip(missing, self._request(list(missing.values()), task)))
            self.cache.put(fresh)
            known |= fresh
        return [known[key] for key in keys]

    def _request(self, texts: list[str], task: str) -> list[list[float]]:
        from google.genai import types

        settings = types.EmbedContentConfig(task_type=task, output_dimensionality=self.dims)
        reply = self._call(lambda client: client.models.embed_content(
            model=self.name, contents=texts, config=settings))
        if len(reply.embeddings) != len(texts):
            raise ServiceError("The embedding service returned the wrong number of vectors.")
        return [item.values for item in reply.embeddings]


class VectorIndex:
    """Vectors only. Text and version details stay in SQLite, so there is one copy to keep right."""

    def __init__(self, path: Path, embedder):
        self.embedder = embedder
        try:
            self.client = QdrantClient(path=str(path))
        except RuntimeError as error:                    # local mode allows one process at a time
            raise ServiceError("The index is already open. Close the app or the other command first.") from error
        # The model is part of the name: vectors from different models must never be mixed.
        self.collection = f"chunks_{embedder.name}_{embedder.dims}"
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(self.collection, vectors_config=models.VectorParams(
                size=embedder.dims, distance=models.Distance.COSINE))

    def add(self, chunks: list[Chunk], vectors: list[list[float]]):
        self.client.upsert(self.collection, [
            models.PointStruct(id=_point_id(c.chunk_id), vector=v,
                               payload={"chunk_id": c.chunk_id, "revision_id": c.revision_id})
            for c, v in zip(chunks, vectors, strict=True)])

    def search(self, question: str, allowed: set[str], limit: int) -> list[tuple[str, float]]:
        if not allowed:
            return []
        found = self.client.query_points(
            self.collection, query=self.embedder.embed_question(question), limit=limit,
            query_filter=_revisions(allowed)).points
        return [(point.payload["chunk_id"], point.score) for point in found]

    def chunk_ids(self) -> dict[str, str]:
        """Every stored chunk id with its revision."""
        stored, offset = {}, None
        while True:
            points, offset = self.client.scroll(self.collection, limit=500, offset=offset)
            stored.update((p.payload["chunk_id"], p.payload["revision_id"]) for p in points)
            if offset is None:
                return stored

    def matches(self, chunk: Chunk) -> float | None:
        """How well the stored vector agrees with one made from the chunk's text: 1.0 is the same.
        None if that cannot be told without asking the embedding service."""
        fresh = self.embedder.known(chunk.index_text)
        found = self.client.retrieve(self.collection, [_point_id(chunk.chunk_id)], with_vectors=True)
        if not fresh or not found:
            return None
        a, b = np.array(fresh), np.array(found[0].vector)
        return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

    def delete(self, chunk_ids):
        if chunk_ids:
            self.client.delete(self.collection, [_point_id(c) for c in chunk_ids])

    def close(self):
        self.client.close()


def _point_id(chunk_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))


def _revisions(allowed: set[str]) -> models.Filter:
    return models.Filter(must=[models.FieldCondition(
        key="revision_id", match=models.MatchAny(any=sorted(allowed)))])


def tokenize(text: str) -> list[str]:
    """Words for BM25. "$4,500" and "4500" become the same word, as do "refund" and "refunds"."""
    words = re.findall(r"\d[\d,]*(?:\.\d+)?|[^\W\d_]+", text.lower())
    result = []
    for word in words:
        if word[0].isdigit():
            result.append(word.replace(",", ""))
        elif word not in STOPWORDS:
            result.append(word[:-1] if len(word) > 3 and word[-1] == "s" and word[-2] != "s" else word)
    return result


class KeywordIndex:
    """Held in memory and rebuilt whenever a document changes."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.words = [tokenize(c.index_text) for c in chunks]
        self.bm25 = BM25Okapi(self.words) if any(self.words) else None

    def search(self, question: str, allowed: set[str], limit: int) -> list[tuple[str, float]]:
        wanted = tokenize(question)
        if not self.bm25 or not wanted:
            return []
        scores = self.bm25.get_scores(wanted)
        hits = [(chunk.chunk_id, float(score)) for chunk, words, score in zip(self.chunks, self.words, scores)
                if chunk.revision_id in allowed and not set(wanted).isdisjoint(words)]
        return sorted(hits, key=lambda hit: -hit[1])[:limit]
