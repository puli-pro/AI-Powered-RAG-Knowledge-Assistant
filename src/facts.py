"""Pulls comparable facts out of chunks: which thing, which field, what value.

Facts are derived from all stored chunks together. Plan names come from price tables, so an
FAQ indexed before the rate card is still understood once the rate card arrives.
"""
import re

from . import config
from .chunker import split_sentences
from .schemas import Chunk, Fact

CURRENCIES = {"$": "USD", "usd": "USD", "₹": "INR", "rs": "INR", "inr": "INR",
              "€": "EUR", "eur": "EUR", "£": "GBP", "gbp": "GBP"}
SCALES = {"k": 1e3, "thousand": 1e3, "lakh": 1e5, "lakhs": 1e5, "m": 1e6, "million": 1e6,
          "crore": 1e7, "crores": 1e7, "bn": 1e9, "billion": 1e9}
MONEY_SIGN = r"[$₹€£]|\b(?:USD|INR|EUR|GBP|Rs)\b\.?"
SCALE = r"(?:\s*(?P<scale>k|m(?!\w)|bn|thousand|million|billion|lakhs?|crores?)\b)"
MONEY = re.compile(rf"(?P<cur>{MONEY_SIGN})\s*(?P<num>\d[\d,]*(?:\.\d+)?){SCALE}?", re.I)
DURATION = re.compile(r"\b(\d+)[\s-]*(day|week|month|year)s?\b", re.I)
MONTHLY = re.compile(r"^\s*(?:/|per|a|each|every)\s*(?:month|mo)\b|^\s*monthly\b", re.I)
# A sentence with one of these may quote an old price, a saving or a range, so it is not a plain price.
UNSURE = re.compile(r"\b(was|were|previously|formerly|save|saving|discount|between|up to|less than|more than)\b"
                    r"|\bfrom\b.*\bto\b", re.I)


def extract_facts(chunks: list[Chunk]) -> list[Fact]:
    facts = [fact for chunk in chunks for row in chunk.rows for fact in _row_facts(chunk, row)]
    labels = {fact.entity: fact.label for fact in facts}
    for chunk in chunks:
        if chunk.content_type == "text":
            for sentence in split_sentences(chunk.text):
                facts += _sentence_facts(chunk, sentence, labels)
    unique = {(f.revision_id, f.entity, f.field, f.value, f.unit): f for f in reversed(facts)}
    return list(reversed(unique.values()))


def entity_key(label: str) -> str:
    words = re.findall(r"[^\W_]+", label.lower())
    while len(words) > 1 and words[-1] in config.PLAN_WORDS:
        words.pop()
    return " ".join(words)


def parse_money(text: str):
    match = MONEY.search(text)
    return (_amount(match), _currency(match), match) if match else None


def _amount(match) -> float:
    return float(match["num"].replace(",", "")) * SCALES.get((match["scale"] or "").lower(), 1)


def _currency(match) -> str:
    return CURRENCIES[match["cur"].lower().rstrip(".")]


def _row_facts(chunk: Chunk, row: dict[str, str]):
    label = row.get("", "")
    if not entity_key(label):
        return
    for column, cell in row.items():
        name = column.lower()
        money, duration = parse_money(cell), DURATION.search(cell)
        found = None
        if money and "setup" in name.replace("-", ""):
            found = "setup_fee", money[0], money[1]
        elif money and re.search(r"price|cost|fee|rate|month", name):
            monthly = "month" in name or MONTHLY.search(cell[money[2].end():])
            found = ("monthly_price", money[0], f"{money[1]}/month") if monthly else ("price", *money[:2])
        elif duration and re.search(r"minimum|term|commitment", name):
            found = "minimum_term", float(duration[1]), duration[2].lower()
        elif duration and "refund" in name:
            found = "refund_window", float(duration[1]), duration[2].lower()
        if found:
            yield Fact(revision_id=chunk.revision_id, chunk_id=chunk.chunk_id, entity=entity_key(label),
                       label=label, field=found[0], value=found[1], unit=found[2],
                       raw_text=f"{label}. {column}: {cell}")


def _sentence_facts(chunk: Chunk, sentence: str, labels: dict[str, str]):
    mentions = find_mentions(sentence, labels)

    def fact(entity, label, field, value, unit):
        return Fact(revision_id=chunk.revision_id, chunk_id=chunk.chunk_id, entity=entity, label=label,
                    field=field, value=value, unit=unit, raw_text=sentence.strip())

    if mentions and not UNSURE.search(sentence):
        start = 0
        for money in MONEY.finditer(sentence):
            before = [m for m in mentions if m[0] < money.start()]
            if before:
                _, entity = before[-1]
                if re.search(r"set-?\s?up fee", sentence[start:money.start()], re.I):
                    yield fact(entity, labels[entity], "setup_fee", _amount(money), _currency(money))
                elif MONTHLY.search(sentence[money.end():]):
                    yield fact(entity, labels[entity], "monthly_price", _amount(money),
                               f"{_currency(money)}/month")
            start = money.end()

    duration = DURATION.search(sentence)
    if duration and len(mentions) == 1 and re.search(r"minimum (term|commitment)", sentence, re.I):
        entity = mentions[0][1]
        yield fact(entity, labels[entity], "minimum_term", float(duration[1]), duration[2].lower())
    window = re.search(r"\bwithin (\d+) (day|week|month)s?\b", sentence, re.I)
    subject = re.search(r"\b(set-?\s?up fee|website project|retainer fee|project fee)s?\b", sentence, re.I)
    # Without a named subject we cannot tell which refund rule this is, so nothing is recorded.
    if window and subject and re.search(r"\brefund", sentence, re.I):
        label = re.sub(r"set-?\s?up", "setup", subject[1].lower())
        yield fact(label, label.capitalize(), "refund_window", float(window[1]), window[2].lower())


def find_mentions(sentence: str, labels: dict[str, str]) -> list[tuple[int, str]]:
    """Known names in the sentence. A shortened name needs a word like "plan" after it, so
    ordinary uses of "growth" are not mistaken for the Growth Retainer."""
    found = {}
    for entity in sorted(labels, key=len, reverse=True):
        core = r"\W+".join(map(re.escape, entity.split()))
        full = r"\W+".join(map(re.escape, re.findall(r"[^\W_]+", labels[entity])))
        pattern = rf"\b(?:{full}|{core}\s+(?:{'|'.join(config.PLAN_WORDS)}))\b"
        for match in re.finditer(pattern, sentence, re.I):
            if not any(s <= match.start() < e for s, (e, _) in found.items()):
                found[match.start()] = (match.end(), entity)
    return sorted((start, entity) for start, (_, entity) in found.items())
