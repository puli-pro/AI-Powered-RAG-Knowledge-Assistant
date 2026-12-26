"""Check 3: is each claim really in the passage it names? No model is involved.

This compares words, numbers, units and plan names. It cannot prove that the model understood
the passage, so the screen always shows the source next to the claim.
"""
import re

from .facts import CURRENCIES, MONEY_SIGN, SCALE, SCALES, find_mentions
from .schemas import Chunk

WORD_NUMBERS = {word: value for value, word in enumerate(
    "two three four five six seven eight nine ten eleven twelve".split(), start=2)}
WORD_NUMBERS |= {"fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "ninety": 90}
UNIT = "hour|day|week|month|quarter|year"
QUANTITY = re.compile(
    rf"(?P<cur>{MONEY_SIGN})?\s*"
    rf"(?<![^\W_])(?P<num>\d+(?:,\d+)*(?:\.\d+)?|{'|'.join(WORD_NUMBERS)}|one(?=[\s-]+(?:{UNIT})s?\b))"
    rf"(?:{SCALE})?"
    rf"(?:\s*(?P<percent>%|per\s?cent\b)|[\s-]*(?:(?:working|business|calendar)\s+)?(?P<unit>{UNIT})s?\b)?", re.I)
PERIODS = {"hour": r"\bhour", "day": r"\b(?:day|daily)", "week": r"\bweek", "month": r"\bmonth|/\s*mo\b",
           "quarter": r"\bquarter", "year": r"\b(?:year|annual|annum)"}
RATE = re.compile(rf"(?:/|\b(?:per|a|an|each|every))\s*(?P<unit>{UNIT}|annum)\b"
                  r"|\b(?P<word>hourly|daily|weekly|monthly|quarterly|yearly|annual(?:ly)?)\b", re.I)
NEGATION = re.compile(r"\b(?:not|no|never|cannot|neither|nor|\w+n't)\b")


def quantities(text: str) -> set[tuple[float, str | None]]:
    """Every number with what it counts: "$4.5k" is (4500, "USD"), "six months" is (6, "month")."""
    found = set()
    for match in QUANTITY.finditer(text):
        number = match["num"].lower()
        value = 1 if number == "one" else WORD_NUMBERS.get(number) or float(number.replace(",", ""))
        value *= SCALES.get((match["scale"] or "").lower(), 1)
        kind = (CURRENCIES[match["cur"].lower().rstrip(".")] if match["cur"]
                else "%" if match["percent"] else match["unit"] and match["unit"].lower())
        found.add((round(value, 4), kind))
    return found


def problem_with(claim: str, quote: str, chunk: Chunk, plans: dict[str, str], asked: set[str]) -> str | None:
    """None if the claim holds up, otherwise the reason it does not.

    plans: names of the plans in the documents. asked: the ones the question is about."""
    before = _text_before(quote, chunk.text)
    if before is None:
        words = plain(quote)
        return ("the quote is too short to prove anything" if words and len(words.split()) < 3 and words in plain(chunk.text)
                else "the quote is not in the passage")
    if NEGATION.search(re.split(r"[.!?;]\s", before)[-1]) and not NEGATION.search(plain(f"{claim} {quote}")):
        return 'the quote leaves out a "not"'

    header = chunk.index_text.partition("\n")[0]         # title, version and date shown to the model
    supported, titled = quantities(quote), {value for value, _ in quantities(header)}
    for value, kind in quantities(claim):
        if not any(value == v and (kind == k or None in (kind, k)) for v, k in supported) \
                and not (kind is None and value in titled):
            return "a number is not in the quote"
    if not _periods(claim) <= {p for p, words in PERIODS.items() if re.search(words, f"{chunk.section} {quote}", re.I)}:
        return "the quote gives a different period"

    # "Growth costs $7,500" must not be proved by quoting the Scale line of the same table.
    named, quoted = mentioned(claim, plans), mentioned(quote, plans)
    source = quote if chunk.content_type == "table" else chunk.text
    about_others = quoted and (named or asked) and not quoted & (named or asked)
    if about_others or not named <= mentioned(f"{chunk.section or ''}. {source}", plans):
        return "the quote is about something else"
    return None


def mentioned(text: str, plans: dict[str, str]) -> set[str]:
    return {entity for _, entity in find_mentions(text, plans)}


def plain(text: str) -> str:
    text = text.translate(str.maketrans("‘’“”–—‹", "''\"\"--<"))
    return " ".join(text.casefold().split())


def _text_before(quote: str, passage: str) -> str | None:
    """What comes before the quote in its passage. None if the quote is too short or not there.
    Whole words and numbers only: "$4" is not a quote from "$4,500"."""
    quote, passage = plain(quote).strip(" \"'.…"), plain(passage)
    if not quote or len(quote.split()) < min(3, len(passage.split())):
        return None
    match = re.search(rf"(?<!\w)(?<!\d[.,]){re.escape(quote)}(?!\w)(?![.,]\d)", passage)
    return passage[:match.start()] if match else None


def _periods(claim: str) -> set[str]:
    """Periods attached to money or named as a rate, such as "per year" or "monthly"."""
    if not any(kind in CURRENCIES.values() for _, kind in quantities(claim)):
        return set()
    words = {(m["unit"] or m["word"]).lower() for m in RATE.finditer(claim)}
    return {period for period, pattern in PERIODS.items() for word in words if re.search(pattern, word)}
