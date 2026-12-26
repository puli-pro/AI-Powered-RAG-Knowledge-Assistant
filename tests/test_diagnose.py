"""Breaks one part of the system at a time and checks that the investigation blames that part.
No API calls. If a step is ever blamed for another step's fault, a test here fails."""
import json
from datetime import date

import pytest

import manage
from src import answer, config, parser, ranking, trace
from src.answer import Claim, ModelOutput, ask
from src.diagnose import diagnose, holds, parts_of, where
from src.ingest import parse
from src.schemas import Identity
from src.search import ServiceError
from tests.conftest import header, pdf, rate_card
from tests.test_answering import GOOD, PRICE, ROW, FlatReranker, says

TODAY = date(2026, 12, 25)
WANTED = "Growth; $4,500"
DROP = parser._drop_repeated_lines


@pytest.fixture
def desk(kb, tmp_path):
    """Adds documents, asks, and investigates, the way "manage.py why" does."""
    class Desk:
        files = []

        def add(self, data, name, stale=None):
            path = tmp_path / name
            path.write_bytes(data)
            self.files = [*self.files, path]
            document = parse(data, name)
            kb.add(stale(document) if stale else document, Identity(**document.found))

        def why(self, model, expect=WANTED, question=PRICE, mode="current", reranker=None, only=None):
            reply = ask(kb, reranker or FlatReranker(), model, question, mode, TODAY)
            record = trace.record(question, reply, mode, TODAY)
            record = trace.Trace(**json.loads(record.model_dump_json()))       # as it comes back from the file
            return diagnose(kb, record, expect, [only] if only else [], self.files)
    desk = Desk()
    desk.kb = kb
    return desk


@pytest.fixture
def stocked(desk):
    desk.add(rate_card("2", "2026-12-01", "$4,500"), "v2.md")
    return desk


def fillers(desk, count=9):
    for n in range(count):
        desk.add((header(f"note-{n}", title=f"Note {n}") + f"# Growth Retainer cost {n}\n\nWhat the Growth Retainer cost covers, part {n}.\n").encode(), f"n{n}.md")


def test_a_right_answer_has_no_cause(stocked):
    report = stocked.why(says(GOOD))
    assert report.cause is None and {s.state for s in report.steps} == {"ok"} and len(report.steps) == 13
    assert report.sources[0]["check"] == "Every word of the quote is on the page."


# ---------- The document ----------

def test_the_document_does_not_say_it(stocked):
    assert stocked.why(says(GOOD), "Growth; $9,999").cause.step == "1. File"


def test_the_document_was_never_added(desk, tmp_path):
    desk.add(rate_card("1", growth="$3,500"), "v1.md")
    newer = tmp_path / "v2.md"
    newer.write_bytes(rate_card("2", "2026-12-01", "$4,500"))
    cause = desk.why(says(("It costs $3,500 per month.", "| v1 |", "Growth Retainer. Monthly price: $3,500.")), only=newer).cause
    assert cause.step == "2. Indexed" and "v2.md" in cause.what


def test_a_newer_version_hides_the_answer(stocked):
    stocked.add(rate_card("3", "2026-12-20", "$5,000"), "v3.md")
    cause = stocked.why(says(("It costs $5,000 per month.", "| v3 |", "Growth Retainer. Monthly price: $5,000."))).cause
    assert cause.step == "5. Versions" and "superseded" in cause.what and "usable" in cause.code


def test_a_version_that_is_not_in_force_yet(stocked):
    stocked.add(rate_card("3", "2027-03-01", "$5,000"), "v3.md")
    assert "scheduled" in stocked.why(says(GOOD), "Growth; $5,000").cause.what


# ---------- Reading ----------

def lines(doc_id="handbook"):
    return [(60 + 14 * n, 10, text) for n, text in enumerate(header(doc_id).strip().split("\n"))]


def test_a_repeated_margin_line_is_blamed_on_the_right_function(desk, monkeypatch):
    monkeypatch.setattr(parser, "_drop_repeated_lines", lossy := lambda pages, known="": [
        [i for i in items if not i.get("edge")] for items in pages])       # a version that keeps no copy
    lossy.__wrapped__ = DROP
    footer = (825, 8, "Support hotline 555 0100")
    pages = [[*(lines() if n == 0 else []), (300, 11, f"Body text about subject {n} for the reader."), footer] for n in range(4)]
    desk.add(pdf(pages), "handbook.pdf")
    cause = desk.why(says(sufficient=False), "555 0100", "What is the support hotline number?").cause
    assert cause.step == "2. Parsed" and "_drop_repeated_lines" in cause.code


def test_words_lost_while_reading_a_page(desk, monkeypatch):
    whole = parser._read_page
    monkeypatch.setattr(parser, "_read_page", lambda page, logos: [i for i in whole(page, logos) if "4,500" not in i["text"]])
    desk.add(pdf([[*lines(), (300, 11, "The Growth plan costs $4,500 per month."), (340, 11, "Ask us about terms.")]]), "handbook.pdf")
    assert "page" in desk.why(says(sufficient=False)).cause.what


def test_a_reading_made_by_an_older_parser(desk):
    def stale(document):
        return document.model_copy(update={"blocks": [b.model_copy(update={"rows": [r for r in b.rows if r[0] != "Growth Retainer"]}) for b in document.blocks]})
    desk.add(rate_card("2", "2026-12-01", "$4,500"), "v2.md", stale)
    cause = desk.why(says(sufficient=False)).cause
    assert cause.step == "2. Parsed" and "older version" in cause.why


def test_facts_split_between_two_chunks(desk):
    middle = " ".join(f"Filler sentence number {n} about nothing in particular." for n in range(80))
    desk.add((header("long") + f"# Plan\n\nAlpha support is included. {middle} Omega costs 77 credits.\n").encode(), "long.md")
    cause = desk.why(says(sufficient=False), "Alpha support; 77 credits", "What does Alpha support cost?").cause
    assert cause.step == "3. Chunks" and "make_chunks" in cause.code


def test_a_vector_that_does_not_belong_to_its_text(stocked):
    chunk = stocked.kb.registry.chunks()[0]
    stocked.kb.vectors.add([chunk], [[1.0] + [0.0] * 63])
    step = next(s for s in stocked.why(says(GOOD)).steps if s.name == "4. Index")
    assert step.state == "note" and "not made from its present text" in step.evidence


def test_a_missing_vector(stocked):
    stocked.kb.vectors.delete([c.chunk_id for c in stocked.kb.registry.chunks()])
    step = next(s for s in stocked.why(says(GOOD)).steps if s.name == "4. Index")
    assert "No vector is stored" in step.evidence


# ---------- Finding ----------

def test_neither_search_ranks_it_high_enough(stocked, monkeypatch):
    fillers(stocked)
    monkeypatch.setattr(config, "TOP_K", 3)
    cause = stocked.why(says(sufficient=False)).cause
    assert cause.step == "6. Search" and "by keywords" in cause.what


def test_the_merged_list_is_cut_too_short(stocked, monkeypatch):
    fillers(stocked)
    monkeypatch.setattr(config, "RERANK_LIMIT", 2)
    assert stocked.why(says(sufficient=False)).cause.step == "7. Fusion"


class Against:
    """A reranker that dislikes the right passage."""
    def score(self, question, texts):
        return [-3.0 if "4,500" in text else 5.0 for text in texts]


def test_the_reranker_puts_it_too_low(stocked):
    fillers(stocked)
    cause = stocked.why(says(sufficient=False), reranker=Against()).cause
    assert cause.step == "8. Reranker" and "Raising MAX_PASSAGES" in cause.fix


def test_the_cutoffs_refuse_a_good_question(stocked, monkeypatch):
    monkeypatch.setattr(config, "DENSE_CUTOFF", 1.1)
    cause = stocked.why(says(GOOD), reranker=FlatReranker(-20)).cause
    assert cause.step == "9. Relevance" and "-20.00 is under -10.7" in cause.what


def test_the_embedding_service_is_down(stocked, monkeypatch):
    def down(*_):
        raise ServiceError("The embedding service could not be reached.")
    monkeypatch.setattr(stocked.kb.vectors.embedder, "embed_question", down)
    report = stocked.why(says(GOOD))
    assert report.cause is None and any("Only keyword search ran" in s.evidence for s in report.steps)
    assert stocked.why(says(GOOD), question="Zzz qqq?").cause.step == "6. Search"
    stocked.add((header("other", title="Other") + "# Cancelling\n\nLeave with 30 days notice.\n").encode(), "other.md")
    cause = stocked.why(says(sufficient=False), "30 days").cause          # an outage, not a poor search
    assert "did not run" in cause.what and "gemini.py" in cause.code


# ---------- Answering ----------

def test_the_model_refuses_what_it_was_given(stocked):
    cause = stocked.why(says(sufficient=False)).cause
    assert cause.step == "11. Model" and "does not contain" not in cause.what and "given the answer in p1" in cause.what


def test_the_model_uses_another_passage(stocked):
    fillers(stocked, 1)
    wrong = ("The Growth Retainer cost covers part 0.", "Note 0", "What the Growth Retainer cost covers, part 0.")
    cause = stocked.why(says(wrong)).cause
    assert cause.step == "11. Model" and "instead" in cause.what


def test_the_model_does_not_answer_at_all(stocked):
    def down(prompt):
        raise ServiceError("The answering service could not be reached.")
    assert "no usable reply" in stocked.why(down).cause.what


def test_the_source_check_removes_a_right_statement(stocked):
    cause = stocked.why(says((GOOD[0], "| v2 |", "The Growth plan is priced at $4,500 monthly."))).cause
    assert cause.step == "12. Source check" and "the quote is not in the passage" in cause.what


def test_a_quote_that_is_too_short_is_called_too_short(stocked):
    cause = stocked.why(says((GOOD[0], "| v2 |", "price: $4,500"))).cause
    assert cause.step == "12. Source check" and "too short" in cause.what


def test_an_authority_replaces_the_value(stocked):
    faq = header("faq", category="faqs", title="Client FAQs") + "# Popular plan\n\nThe Growth Retainer costs $3,500 per month.\n"
    stocked.add(faq.encode(), "faq.md")
    said = ("The Growth Retainer costs $3,500 per month.", "Client FAQs", "The Growth Retainer costs $3,500 per month.")
    cause = stocked.why(says(said), "Growth; $3,500").cause
    assert cause.step == "12. Source check" and "FIELD_AUTHORITY" in cause.why


# ---------- Tracing an answer backwards ----------

def test_a_table_value_read_into_the_wrong_row_is_noticed(desk, monkeypatch):
    whole = parser._read_page

    def swapped(page, logos):
        items = whole(page, logos)
        for item in items:
            if item["kind"] == "table":
                item["rows"][1][1], item["rows"][2][1] = item["rows"][2][1], item["rows"][1][1]
        return items
    monkeypatch.setattr(parser, "_read_page", swapped)
    desk.add(pdf([lines("rate-card")], table_on=1), "card.pdf")
    said = ("The Growth Retainer costs $7,000.", "Growth Retainer", "Growth Retainer. Monthly price: $7,000.")
    report = desk.why(says(said), "Growth Retainer; $3,500")
    assert "beside the name of another row" in report.sources[0]["check"]
    assert report.cause.step == "2. Parsed" and "_table_cells" in report.cause.code     # not the model, which read what it was given
    assert [s.name for s in report.steps].count("2. Parsed") == 1


def test_a_word_that_is_not_on_the_page_is_noticed(desk):
    def stale(document):
        return document.model_copy(update={"blocks": [b.model_copy(update={"text": b.text.replace("$4,500", "$4,800")}) for b in document.blocks]})
    desk.add(pdf([[*lines(), (300, 11, "The Growth plan costs $4,500 per month.")]]), "handbook.pdf", stale)
    said = ("The Growth plan costs $4,800 per month.", "4,800", "The Growth plan costs $4,800 per month.")
    assert "NOT on the page: 4800" in desk.why(says(said)).sources[0]["check"]


# ---------- Tools ----------

def test_numbers_are_matched_whole():
    assert holds("It costs $4,500.", parts_of("4500")) and not holds("It costs $4,500.", parts_of("500"))
    assert not holds("It costs 4.50", parts_of("50")) and holds("Within 30 days", parts_of("30 days; within"))
    with pytest.raises(ValueError):
        parts_of(" ; ")


def test_code_locations_are_real():
    name, line = where(ranking.fuse).split()[0].split(":")
    source = (config.ROOT / name).read_text(encoding="utf-8").splitlines()
    assert source[int(line) - 1].startswith("def fuse(")


def test_records_are_kept_and_limited(stocked, monkeypatch):
    monkeypatch.setattr(trace, "KEEP", 3)
    reply = ask(stocked.kb, FlatReranker(), says(GOOD), PRICE, today=TODAY)
    for n in range(5):
        trace.save(trace.record(f"{PRICE} {n}", reply))
    kept = trace.load()
    assert [t.question[-1] for t in kept] == ["2", "3", "4"]
    assert "<passage id=" in kept[-1].prompt and kept[-1].output["claims"][0]["quote"] == ROW


def test_the_command_reads_the_last_record_from_a_copy(stocked, tmp_path, monkeypatch, capsys):
    kb = stocked.kb
    trace.save(trace.record(PRICE, ask(kb, FlatReranker(), says(sufficient=False), PRICE, today=TODAY)))
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "STORAGE_DIR", tmp_path / "storage")
    monkeypatch.setattr(config, "PARSED_DIR", tmp_path / "parsed")
    build = manage.KnowledgeBase
    monkeypatch.setattr(manage, "KnowledgeBase", lambda storage, parsed: build(storage, parsed, kb.vectors.embedder))
    monkeypatch.setattr("sys.argv", ["manage.py", "why", "--expect", WANTED, "--file", str(tmp_path / "v2.md"), "--prompt"])
    assert manage.main() == 0                                  # the original index is still open here, as it is in the app
    said = capsys.readouterr().out
    assert "ROOT CAUSE  11. Model" in said and "PROMPT\n<passage" in said


def test_only_safe_settings_can_be_tried(monkeypatch):
    monkeypatch.setattr(config, "MAX_PASSAGES", 5)
    monkeypatch.setattr(config, "CHUNK_TOKENS", 320)
    assert not manage.change_settings(["MAX_PASSAGES=8"]) and config.MAX_PASSAGES == 8
    assert manage.change_settings(["CHUNK_TOKENS=160"])
    with pytest.raises(ValueError):
        manage.change_settings(["GEMINI_API_KEY=x"])


def test_model_output_type_is_unchanged():
    reply = ModelOutput(claims=[Claim(text="a", chunk_id="p1", quote="b")], evidence_sufficient=True)
    assert answer.Answer("answered", output=reply).output.claims[0].chunk_id == "p1"
