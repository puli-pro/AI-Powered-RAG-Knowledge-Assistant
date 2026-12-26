"""Finds the best passages for a question and decides whether any are relevant (check 1)."""
from dataclasses import dataclass, field

from . import config
from .gemini import ServiceError
from .registry import Library
from .schemas import Chunk


@dataclass
class Hit:
    chunk_id: str
    dense_rank: int | None = None
    dense_score: float | None = None
    bm25_rank: int | None = None
    bm25_score: float | None = None
    rrf: float = 0.0
    rerank: float = 0.0
    kept: bool = False


@dataclass
class Retrieval:
    hits: list[Hit] = field(default_factory=list)          # best first, for the Inspector
    chunks: dict[str, Chunk] = field(default_factory=dict) # every chunk this question may use
    relevant: bool = False
    library: Library | None = None                         # the state of the documents at that moment
    degraded: str = ""                                     # why only keyword search was used, if it was

    @property
    def passages(self) -> list[Chunk]:
        return [self.chunks[h.chunk_id] for h in self.hits if h.kept]


class Reranker:
    """Uses transformers directly: it starts much faster than sentence-transformers."""

    def __init__(self):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        def load(kind):
            try:                                           # no network once downloaded
                return kind.from_pretrained(config.RERANKER_MODEL, local_files_only=True)
            except OSError:
                return kind.from_pretrained(config.RERANKER_MODEL)

        self.tokenizer = load(AutoTokenizer)
        self.model = load(AutoModelForSequenceClassification).eval()

    def score(self, question: str, texts: list[str]) -> list[float]:
        import torch

        batch = self.tokenizer([question] * len(texts), texts, padding=True, truncation="only_second",
                               max_length=512, return_tensors="pt")
        with torch.inference_mode():
            return self.model(**batch).logits[:, 0].tolist()


def fuse(dense: list[tuple[str, float]], sparse: list[tuple[str, float]]) -> list[Hit]:
    hits: dict[str, Hit] = {}
    for name, results in (("dense", dense), ("bm25", sparse)):
        for rank, (chunk_id, score) in enumerate(results, start=1):
            hit = hits.setdefault(chunk_id, Hit(chunk_id))
            setattr(hit, f"{name}_rank", rank)
            setattr(hit, f"{name}_score", score)
            hit.rrf += 1 / (config.RRF_K + rank)
    return sorted(hits.values(), key=lambda h: -h.rrf)


def retrieve(kb, reranker, question: str, mode: str = "current", today=None) -> Retrieval:
    library = kb.registry.library(today)
    allowed = library.in_force if mode == "audit" else library.current
    chunks = {c.chunk_id: c for c in library.chunks if c.revision_id in allowed}
    sparse, degraded = kb.keywords.search(question, allowed, config.TOP_K), ""
    try:
        dense = kb.vectors.search(question, allowed, config.TOP_K)
    except ServiceError as error:                          # half a search is better than none, if it finds anything
        if not sparse:
            raise
        dense, degraded = [], str(error)
    hits = fuse(dense, sparse)
    hits = [h for h in hits if h.chunk_id in chunks][:config.RERANK_LIMIT]
    if not hits:
        return Retrieval(chunks=chunks, library=library)

    for hit, score in zip(hits, reranker.score(question, [chunks[h.chunk_id].index_text for h in hits])):
        hit.rerank = score
    hits.sort(key=lambda h: -h.rerank)

    closest = max(hits, key=lambda h: h.dense_score or 0)
    keep = hits[:config.MAX_PASSAGES]
    if closest not in keep:                                # the reranker can misjudge everyday wording
        keep[-1] = closest
    for hit in keep:
        hit.kept = True
    relevant = (closest.dense_score or 0) >= config.DENSE_CUTOFF or hits[0].rerank >= config.RERANK_CUTOFF
    return Retrieval(hits, chunks, relevant, library, degraded)
