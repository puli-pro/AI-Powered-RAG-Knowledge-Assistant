"""Compares stored facts across documents and versions. No model is involved."""
import re
from dataclasses import dataclass
from typing import Literal

from . import config
from .schemas import Fact, Revision

# Words in a question that point at each field.
FIELD_WORDS = {
    "monthly_price": r"cost|price|pricing|much|fee|charge|rate|pay",
    "price": r"cost|price|pricing|much|charge|rate|pay",
    "setup_fee": r"set-?\s?up",
    "minimum_term": r"minimum|term|commit|contract|how long",
    "refund_window": r"refund|money back",
}
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
PAST = re.compile(
    r"\b(?:used? to|previous(?:ly)?|former(?:ly)?|original(?:ly)?|was|were|last (?:year|month|version)"
    r"|(?:old|older|earlier) (?:\w+ )?(?:price|pricing|rate|version|cost|fee)s?|did\b.{0,60}\b(?:cost|charge|pay)"
    rf"|before (?:the (?:\w+ )?(?:increase|change|update|rise)|it (?:changed|went)|\d{{4}}|{MONTHS}))\b", re.I)
CHANGE = re.compile(r"\b(?:chang|increas|rais|rise|rose|updat|decreas|go(?:ing|es|ne)? (?:up|down)|went (?:up|down))", re.I)


@dataclass
class Conflict:
    kind: Literal["updated", "outranked", "unresolved"]
    winner: Fact                 # for "unresolved" this is simply the first of the two
    other: Fact


def compare(facts: list[Fact], revisions: list[Revision], current: set[str], in_force: set[str]) -> list[Conflict]:
    """Only the same entity, field and unit are ever compared."""
    by_id = {r.revision_id: r for r in revisions}
    groups: dict[tuple, list[Fact]] = {}
    for fact in facts:
        if fact.revision_id in in_force:
            groups.setdefault((fact.entity, fact.field, fact.unit), []).append(fact)

    found = []
    for (_, field, _), group in groups.items():
        live = [f for f in group if f.revision_id in current]
        if not live:
            continue
        for fact in live:                                  # the previous version of the same document
            doc = by_id[fact.revision_id].doc_id
            older = [f for f in group if f.revision_id not in current and by_id[f.revision_id].doc_id == doc]
            if older:
                previous = max(older, key=lambda f: by_id[f.revision_id].order)
                if previous.value != fact.value:
                    found.append(Conflict("updated", fact, previous))

        leaders = [f for f in live if by_id[f.revision_id].category == config.FIELD_AUTHORITY.get(field)]
        first = (leaders or live)[0]
        # An authority only settles a disagreement if its own documents agree with each other.
        settled = bool(leaders) and all(f.value == first.value for f in leaders)
        found += [Conflict("outranked" if settled else "unresolved", first, fact)
                  for fact in live if fact.value != first.value]
    return found


def asked_about(question: str, conflicts: list[Conflict], entities=()) -> list[Conflict]:
    """Conflicts a question touches: it names the field, and either names the thing or names none.

    entities: every plan or service in the documents, so "Starter" is not given Growth's conflict."""
    by_field = [c for c in conflicts if c.winner.field in FIELD_WORDS
                and re.search(rf"\b(?:{FIELD_WORDS[c.winner.field]})", question, re.I)]
    named = [c for c in by_field if names(question, c.winner.entity)]
    return named if named or any(names(question, entity) for entity in entities) else by_field


def looks_back(question: str, conflicts: list[Conflict], entities) -> list[Conflict]:
    """The updates a question asks about when it wants the earlier value, such as "the old price"."""
    if not PAST.search(question):
        return []
    return [c for c in asked_about(question, conflicts, entities) if c.kind == "updated"
            and (names(question, c.winner.entity) or re.search(r"\bpric", question, re.I))]


def names(question: str, entity: str) -> bool:
    """Loose on purpose: people ask about "Growth", not "the Growth Retainer"."""
    return bool(re.search(r"\b" + r"\W+".join(map(re.escape, entity.split())) + r"\b", question, re.I))


def describe(conflict: Conflict, revisions: list[Revision]) -> str:
    by_id = {r.revision_id: r for r in revisions}
    new, old = by_id[conflict.winner.revision_id], by_id[conflict.other.revision_id]
    what = f"{conflict.winner.label} {conflict.winner.field.replace('_', ' ')}"
    a, b = amount(conflict.winner), amount(conflict.other)
    if conflict.kind == "updated":
        date = f"{new.effective_date.day} {new.effective_date:%B %Y}"
        return f"{what}: updated from {b} (version {old.version}) to {a} (version {new.version}), effective {date}."
    if conflict.kind == "outranked":
        return f"{what}: {old.title} still says {b}. {new.title} is the authority and says {a}."
    if new.revision_id == old.revision_id:
        return f"{what}: {new.title} gives both {a} and {b}."
    return f"{what}: {new.title} says {a}, but {old.title} says {b}. Neither has priority."


def amount(fact: Fact) -> str:
    number = f"{fact.value:,.2f}".removesuffix(".00")
    currency, _, period = fact.unit.partition("/")
    symbol = {"USD": "$", "INR": "₹", "EUR": "€", "GBP": "£"}.get(currency)
    if symbol:
        return f"{symbol}{number}" + (f" per {period}" if period else "")
    return f"{number} {fact.unit}" + ("" if fact.value == 1 else "s")
