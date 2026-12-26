from datetime import date

import pytest

from src import config
from src.ingest import NeedsConfirmation, parse
from src.schemas import Identity
from src.search import ServiceError, VectorIndex
from tests.conftest import header, rate_card

TODAY = date(2026, 12, 25)


def add(kb, data, name="card.md", **options):
    document = parse(data, name)
    return kb.add(document, Identity(**document.found), **options)


def found(kb, question, mode="current", today=TODAY):
    """Revisions returned by each index."""
    allowed = kb.registry.searchable(mode, today)
    return [{hit[0].split("#c")[0] for hit in index.search(question, allowed, 20)}
            for index in (kb.vectors, kb.keywords)]


def versions(kb, mode="current", today=TODAY):
    return sorted(r.split("#")[0] for r in kb.registry.searchable(mode, today))


V1, V2 = rate_card("1", "2026-01-01", "$3,500"), rate_card("2", "2026-12-01", "$4,500")


@pytest.mark.parametrize("order", [(V1, V2), (V2, V1)])
def test_newer_version_is_current_whatever_the_upload_order(kb, order):
    assert [add(kb, data).situation for data in order] == ["new_document", "new_version"]
    assert versions(kb) == ["rate-card@2"]
    assert versions(kb, "audit") == ["rate-card@1", "rate-card@2"]
    for hits in found(kb, "Growth Retainer price"):
        assert len(hits) == 1 and next(iter(hits)).startswith("rate-card@2")
    for hits in found(kb, "Growth Retainer price", "audit"):
        assert len(hits) == 2


def test_future_version_waits_for_its_date(kb):
    add(kb, V1), add(kb, V2)
    assert versions(kb, today=date(2026, 11, 30)) == ["rate-card@1"]
    assert versions(kb, "audit", date(2026, 11, 30)) == ["rate-card@1"]
    assert versions(kb, today=date(2026, 12, 1)) == ["rate-card@2"]
    assert [kb.registry.label(r, date(2026, 11, 30)) for r in kb.registry.revisions()] == ["current", "scheduled"]


def test_version_ten_is_newer_than_version_nine(kb):
    add(kb, rate_card("10", growth="$10")), add(kb, rate_card("9", growth="$9"))
    assert versions(kb) == ["rate-card@10"]


def test_same_file_is_not_indexed_twice(kb):
    add(kb, V1)
    before = kb.vectors.chunk_ids()
    assert add(kb, V1).situation == "unchanged" and kb.vectors.chunk_ids() == before


def test_correction_needs_agreement_and_touches_one_version(kb):
    old = add(kb, V1).revision.revision_id
    add(kb, V2)
    fixed = rate_card("1", "2026-01-01", "$3,600")
    with pytest.raises(NeedsConfirmation):
        add(kb, fixed)
    result = add(kb, fixed, replace=True)
    assert result.replaced == [old]
    assert versions(kb, "audit") == ["rate-card@1", "rate-card@2"]
    assert old not in set(kb.vectors.chunk_ids().values())
    prices = {f.value for f in kb.registry.facts() if (f.entity, f.field) == ("growth", "monthly_price")}
    assert prices == {3600, 4500}


def test_failed_upload_leaves_the_old_answer_working(open_kb, embedder):
    kb = open_kb()
    add(kb, V1)
    before = found(kb, "Growth price")
    embedder.fail = True
    with pytest.raises(ConnectionError):
        add(kb, V2)
    assert found(kb, "Growth price") == before and versions(kb, "audit") == ["rate-card@1"]
    embedder.fail = False
    kb = open_kb()                                       # restart clears the leftovers
    assert not kb.registry.revisions("staging") and found(kb, "Growth price") == before
    assert add(kb, V2).situation == "new_version" and versions(kb) == ["rate-card@2"]


def test_crash_before_publish_leaves_nothing_searchable(open_kb, monkeypatch):
    kb = open_kb()
    add(kb, V1)

    def crash(*_):
        raise RuntimeError("power cut")
    monkeypatch.setattr(kb.registry, "publish", crash)
    with pytest.raises(RuntimeError):
        add(kb, V2)                                      # vectors for v2 are now stored
    assert len(set(kb.vectors.chunk_ids().values())) == 2
    assert versions(kb, "audit") == ["rate-card@1"]
    assert len(found(kb, "Growth price", "audit")[0]) == 1
    assert len(set(open_kb().vectors.chunk_ids().values())) == 1


def test_error_while_publishing_rolls_back(kb, monkeypatch):
    add(kb, V1)

    def broken(_):
        raise RuntimeError("bad fact")
    monkeypatch.setattr("src.ingest.extract_facts", broken)
    with pytest.raises(RuntimeError):
        add(kb, rate_card("1", growth="$1"), replace=True)
    assert "$3,500" in kb.registry.chunks()[0].text and len(kb.registry.revisions()) == 1


def test_remove_deletes_one_version_everywhere(kb):
    add(kb, V1)
    newest = add(kb, V2).revision.revision_id
    kb.remove(newest)
    assert versions(kb) == ["rate-card@1"]
    assert newest not in set(kb.vectors.chunk_ids().values())
    assert newest not in {f.revision_id for f in kb.registry.facts()}
    assert [p.name.split("_")[1] for p in kb.parsed_dir.iterdir()] == ["v1"]   # cached text goes too
    assert add(kb, V2).situation == "new_version"        # and it can come back


def test_faq_indexed_first_is_understood_once_the_rate_card_arrives(kb):
    add(kb, (header("faq", category="faqs", title="FAQ") + "The Growth Retainer costs $3,500 per month.").encode(), "faq.md")
    assert kb.registry.facts() == []
    add(kb, V2)
    prices = {f.revision_id.split("@")[0]: f.value for f in kb.registry.facts() if f.field == "monthly_price" and f.entity == "growth"}
    assert prices == {"faq": 3500, "rate-card": 4500}


def test_everything_survives_a_restart(open_kb):
    kb = open_kb()
    add(kb, V1), add(kb, V2)
    before = found(kb, "Growth price", "audit"), kb.registry.facts()
    kb = open_kb()
    assert (found(kb, "Growth price", "audit"), kb.registry.facts()) == before and kb.missing_vectors() == []


def test_opening_the_index_twice_gives_a_clear_message(kb, embedder):
    with pytest.raises(ServiceError, match="already open"):
        VectorIndex(kb.registry.path.parent / "qdrant", embedder)


def test_reindex_applies_new_chunk_size(kb, monkeypatch):
    text = header("guide", title="Guide") + " ".join(f"Step {i} describes another part of the work." for i in range(80))
    before = add(kb, text.encode(), "guide.md").chunks
    monkeypatch.setattr(config, "CHUNK_TOKENS", 120)
    assert kb.reindex() == 1
    assert len(kb.registry.chunks()) > before and kb.missing_vectors() == []
    monkeypatch.setattr(config, "CHUNK_TOKENS", 320)
    kb.reindex()
    assert len(kb.registry.chunks()) == before == len(kb.vectors.chunk_ids())


def test_a_changed_embedding_model_is_noticed_and_fixed_by_reindexing(kb, open_kb, embedder):
    document = parse(rate_card(), "v1.md")
    kb.add(document, Identity(**document.found))
    embedder.name = "another-model"
    reopened = open_kb()
    assert reopened.needs_reindex == [reopened.registry.revisions()[0].revision_id]
    reopened.reindex()
    assert reopened.needs_reindex == []
