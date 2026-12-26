"""Checks against the real Gemini API and the real reranker. Needs a key and uses a little quota.

Run with:  python -m pytest -m live
"""
import math
import os

import pytest

from src import config
from src.ingest import KnowledgeBase, parse
from src.schemas import Identity
from src.search import GeminiEmbedder, ServiceError
from tests.conftest import header, rate_card

pytestmark = pytest.mark.live

POLICY = (header("policies", category="policies", title="Client Policies") + """# Cancelling a retainer

A retainer can be cancelled after its minimum term with 30 days of written notice.

# Support hours

Support is available Monday to Friday, 9:30 to 18:30 India Standard Time.
""").encode()


@pytest.fixture(scope="module")
def live_kb(tmp_path_factory):
    if not os.getenv("GEMINI_API_KEY"):
        pytest.skip("GEMINI_API_KEY is not set")
    folder = tmp_path_factory.mktemp("live")
    kb = KnowledgeBase(folder / "storage", folder / "parsed")
    for name, data in [("v1.md", rate_card("1", "2026-01-01", "$3,500")),
                       ("v2.md", rate_card("2", "2026-12-01", "$4,500")), ("policies.md", POLICY)]:
        document = parse(data, name)
        kb.add(document, Identity(**document.found))
    yield kb
    kb.close()


def test_real_embeddings_have_the_expected_size(live_kb):
    vector = live_kb.vectors.embedder.embed_question("How much is the Growth plan?")
    assert len(vector) == config.EMBEDDING_DIMS and math.hypot(*vector) > 0
    assert live_kb.missing_vectors() == []


@pytest.mark.parametrize("question, section", [
    ("How do I stop working with you?", "Cancelling a retainer"),       # shares no key word
    ("When can I reach someone for help?", "Support hours"),
    ("What does the bigger plan cost each month?", "Monthly plans")])
def test_vector_search_understands_meaning(live_kb, question, section):
    allowed = live_kb.registry.searchable("current")
    best, _ = live_kb.vectors.search(question, allowed, 5)[0]
    assert next(c.section for c in live_kb.registry.chunks() if c.chunk_id == best) == section


def test_only_the_current_version_is_searched(live_kb):
    question = "Growth Retainer monthly price"
    for mode, expected in (("current", {"2"}), ("audit", {"1", "2"})):
        hits = live_kb.vectors.search(question, live_kb.registry.searchable(mode), 20)
        assert {h[0].split("@")[1].split("#")[0] for h in hits if h[0].startswith("rate-card")} == expected


def test_wrong_key_is_a_service_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    with pytest.raises(ServiceError, match="refused"):
        GeminiEmbedder().embed_question("hello")
