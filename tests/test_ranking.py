import pytest

from src import config
from src.ingest import parse
from src.ranking import fuse, retrieve
from src.schemas import Identity
from tests.conftest import header


def test_fusion_rewards_agreement():
    hits = fuse([("a", .9), ("b", .8)], [("b", 4.0), ("c", 3.0)])
    assert [h.chunk_id for h in hits] == ["b", "a", "c"] and hits[0].rrf == pytest.approx(1 / 62 + 1 / 61)


class ByLength:
    """Scores longer passages higher, so the order is known."""
    def score(self, question, texts):
        return [float(len(t)) for t in texts]


def test_closest_passage_is_kept_even_if_the_reranker_dislikes_it(kb):
    for i in range(8):
        text = header(f"d{i}", title=f"Doc {i}") + f"# Part\n\n{'filler ' * (20 + i)}\n"
        document = parse(text.encode(), f"d{i}.md")
        kb.add(document, Identity(**document.found))
    document = parse((header("target", title="Refund") + "# Refund\n\nRefund rules.\n").encode(), "t.md")
    kb.add(document, Identity(**document.found))
    found = retrieve(kb, ByLength(), "refund rules")
    assert len(found.passages) == config.MAX_PASSAGES
    assert any("Refund rules" in p.text for p in found.passages)
    assert found.hits[0].rerank == max(h.rerank for h in found.hits)


def test_only_the_best_of_the_merged_list_is_reranked(kb, monkeypatch):
    monkeypatch.setattr(config, "RERANK_LIMIT", 3)
    for i in range(8):
        document = parse((header(f"d{i}", title=f"Doc {i}") + f"# Part\n\nrefund rules {'filler ' * i}\n").encode(), f"d{i}.md")
        kb.add(document, Identity(**document.found))
    found = retrieve(kb, ByLength(), "refund rules")
    closest, _ = kb.vectors.search("refund rules", kb.registry.searchable(), 1)[0]
    assert len(found.hits) == 3 and closest in {h.chunk_id for h in found.hits}
