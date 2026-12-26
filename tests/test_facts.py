import pytest

from src.chunker import make_chunks
from src.facts import extract_facts
from src.parser import parse
from src.schemas import Identity
from src.search import tokenize
from tests.conftest import header, rate_card

WHO = Identity(doc_id="x", title="T", category="c", version="1", effective_date="2026-01-01")


def facts_in(sentence, table=rate_card()):
    chunks = make_chunks(parse(table, "a.md").blocks, WHO, "table")
    chunks += make_chunks(parse((header() + sentence).encode(), "b.md").blocks, WHO, "text")
    return [(f.entity, f.field, f.value, f.unit) for f in extract_facts(chunks) if f.revision_id == "text"]


def test_table_facts_keep_plans_apart():
    found = {(f.entity, f.field): (f.value, f.unit)
             for f in extract_facts(make_chunks(parse(rate_card(), "a.md").blocks, WHO, "r"))}
    assert found == {
        ("starter", "monthly_price"): (1500, "USD/month"), ("starter", "setup_fee"): (500, "USD"),
        ("starter", "minimum_term"): (3, "month"), ("growth", "monthly_price"): (3500, "USD/month"),
        ("growth", "setup_fee"): (1000, "USD"), ("growth", "minimum_term"): (6, "month")}


@pytest.mark.parametrize("sentence, expected", [
    ("The Growth Retainer costs $3,500 per month.", [("growth", "monthly_price", 3500, "USD/month")]),
    ("Our growth plan is ₹2,75,000/month.", [("growth", "monthly_price", 275000, "INR/month")]),
    ("The Growth plan is Rs. 2.5 lakh a month.", [("growth", "monthly_price", 250000, "INR/month")]),
    ("Starter Retainer is $1,500 per month and Growth Retainer is $3,500 per month.",
     [("starter", "monthly_price", 1500, "USD/month"), ("growth", "monthly_price", 3500, "USD/month")]),
    ("The Growth Retainer has a setup fee of $1,000.", [("growth", "setup_fee", 1000, "USD")]),
    ("The Growth Retainer has a minimum term of 6 months.", [("growth", "minimum_term", 6, "month")]),
    ("The setup fee can be refunded within 14 days.", [("setup fee", "refund_window", 14, "day")]),
    ("We saw growth of $3,500 per month.", []),
    ("The Growth Retainer was $3,000 per month.", []),
    ("Save $200 per month on the Growth Retainer.", []),
    ("Ad spend above $5,000 per month needs approval.", []),
])
def test_sentence_facts(sentence, expected):
    assert facts_in(sentence) == expected


def test_money_matches_plain_numbers_in_keyword_search():
    assert tokenize("Refunds of $4,500") == tokenize("refund 4500")
