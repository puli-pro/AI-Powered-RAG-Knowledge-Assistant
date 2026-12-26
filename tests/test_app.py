"""The screen starts, answers, refuses and reports outages. No API calls."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import src.answer
import src.ingest
import src.ranking
from src.ingest import parse
from src.schemas import Identity
from src.search import ServiceError
from tests.conftest import rate_card
from tests.test_answering import GOOD, FlatReranker, says

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def screen(kb, monkeypatch):
    import streamlit as st
    st.cache_resource.clear()
    document = parse(rate_card("2", "2026-12-01", "$4,500"), "v2.md")
    kb.add(document, Identity(**document.found))
    monkeypatch.setattr(src.ingest, "KnowledgeBase", lambda: kb)
    monkeypatch.setattr(src.ranking, "Reranker", FlatReranker)

    def start(model):
        monkeypatch.setattr(src.answer, "Generator", lambda: model)
        return AppTest.from_file(APP, default_timeout=30).run()
    yield start
    st.cache_resource.clear()


def ask_button(app):
    return next(b for b in app.button if b.label == "Ask")


def put(app, question):
    app.text_input[0].set_value(question)
    return ask_button(app).click().run()


def html(app):
    return " ".join(m.value for m in app.markdown)


def test_answer_shows_text_and_citation(screen):
    app = put(screen(says(GOOD)), "What does the Growth Retainer cost?")
    assert not app.exception and GOOD[0] in html(app)
    text = html(app)
    assert "[v2.md | Section: Monthly plans]" in text                    # the citation the app built, on the source card
    assert 'class="fn c1" data-n="1"' in text and 'class="src c1" data-n="1"' in text    # footnote and card share a number


def test_one_source_used_twice_keeps_one_number(screen):
    row = "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months."
    again = ("The setup fee is $1,000.", "| v2 |", row)
    text = html(put(screen(says(("The monthly price is $4,500.", "| v2 |", row), again)), "What does the Growth Retainer cost?"))
    assert text.count('class="src ') == 1 and "1 source<" in text


def test_refusal_says_what_stopped_it(screen):
    app = put(screen(says(sufficient=False)), "Any discount?")
    assert "The documents don't say" in html(app)
    assert "The nearest is v2.md, Monthly plans." in html(app)


def test_outage_is_not_shown_as_a_refusal(screen):
    def down(_):
        raise ServiceError("The answering service could not be reached.")
    text = html(put(screen(down), "Any discount?"))
    assert "could not be reached" in text and "does not mean the answer is missing" in text
    assert "The documents don't say" not in text


def test_blank_question(screen):
    assert "Type a question" in put(screen(says(GOOD)), " ").warning[0].value


def test_demo_question_fills_the_box_and_waits_for_ask(screen):
    app = screen(says(GOOD))
    demo = next(b for b in app.button if b.label == "What does the Growth Retainer cost?")
    app = demo.click().run()
    assert app.text_input[0].value == "What does the Growth Retainer cost?"
    assert not app.exception and GOOD[0] not in html(app)            # nothing was searched yet
    app = ask_button(app).click().run()
    assert GOOD[0] in html(app)


def test_document_text_cannot_inject_markup(screen):
    evil = ("<script>alert(1)</script> $4,500", "| v2 |", "Growth Retainer. Monthly price: $4,500.")
    text = html(put(screen(says(evil)), "What does the Growth Retainer cost?"))
    assert "<script>" not in text


def test_quote_is_highlighted_in_the_source(screen):
    app = put(screen(says(GOOD)), "What does the Growth Retainer cost?")
    assert "<mark>Growth Retainer. Monthly price: $4,500.</mark>" in html(app)


def test_answer_survives_its_document_being_removed(screen, kb):
    app = put(screen(says(GOOD)), "What does the Growth Retainer cost?")
    kb.remove(kb.registry.revisions()[0].revision_id)
    app = app.run()
    assert not app.exception and GOOD[0] in html(app)
    assert any("documents have changed" in c.value for c in app.caption)


def test_one_confirmation_removes_only_one_version(screen, kb):
    for version, date, price in (("1", "2026-01-01", "$3,500"), ("3", "2027-01-01", "$5,000")):
        document = parse(rate_card(version, date, price), f"v{version}.md")
        kb.add(document, Identity(**document.found))
    app = screen(says(GOOD))
    app.sidebar.radio[0].set_value("Documents").run()
    app.checkbox[0].check().run()
    app = next(b for b in app.button if b.label == "Remove version").click().run()
    assert len(kb.registry.revisions()) == 2 and not app.checkbox[0].value
    assert next(b for b in app.button if b.label == "Remove version").disabled


def test_a_question_about_the_past_says_it_searched_replaced_documents(screen, kb):
    document = parse(rate_card("1"), "v1.md")
    kb.add(document, Identity(**document.found))
    app = put(screen(says(sufficient=False)), "What did the Growth Retainer cost before the increase?")
    assert any("earlier version" in c.value for c in app.caption)


def test_the_screen_says_when_only_keywords_were_searched(screen, kb, monkeypatch):
    def down(*_):
        raise ServiceError("The embedding service has used up its free requests for today.")
    monkeypatch.setattr(kb.vectors.embedder, "embed_question", down)
    text = html(put(screen(says(GOOD)), "What does the Growth Retainer cost?"))
    assert GOOD[0] in text and "Searched by matching words only" in text


def test_the_daily_limit_message_does_not_suggest_trying_again_soon(screen, kb, monkeypatch):
    def down(*_):
        raise ServiceError("The embedding service has used up its free requests for today.")
    monkeypatch.setattr(kb.vectors.embedder, "embed_question", down)
    text = html(put(screen(says(sufficient=False)), "What does the Growth Retainer cost?"))
    assert "Only part of the search is working" in text and "Try again in a moment" not in text


def test_conversation_keeps_earlier_answers_and_can_show_their_sources(screen):
    app = put(screen(says(GOOD)), "What does the Growth Retainer cost?")
    app = put(app, "And what is the minimum term?")
    text = html(app)
    assert text.count('class="bubble-row"') == 2 and "What does the Growth Retainer cost?" in text
    assert 'class="fn c1 old"' in text                               # the earlier answer no longer drives the source cards
    app = next(b for b in app.button if b.label == "Show its sources").click().run()
    assert not app.exception and "For: <b>What does the Growth Retainer cost?</b>" in html(app)
    app = next(b for b in app.button if b.label == "Clear conversation").click().run()
    assert 'class="bubble-row"' not in html(app)
