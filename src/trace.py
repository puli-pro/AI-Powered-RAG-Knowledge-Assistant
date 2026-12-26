"""A record of one question: everything each step received and returned, so a wrong answer can be
investigated later, even after the app is closed or the documents have changed.

The records stay on this computer in data/traces.jsonl. They hold questions and passages, so the
file is left out of git.
"""
import json
from dataclasses import asdict
from datetime import date, datetime

from pydantic import BaseModel

from . import config

SETTINGS = ("TOP_K", "RRF_K", "RERANK_LIMIT", "MAX_PASSAGES", "DENSE_CUTOFF", "RERANK_CUTOFF", "ANSWER_MODEL",
            "EMBEDDING_MODEL", "EMBEDDING_DIMS", "RERANKER_MODEL", "CHUNK_TOKENS", "HEADER_TOKENS", "OVERLAP_TOKENS",
            "ATTACHED_TOKENS")
KEEP = 200                       # older records are dropped


class Trace(BaseModel):
    id: str
    question: str
    mode: str                    # what the person chose: current or audit
    looked_back: bool            # the question asked for an earlier value, so replaced versions were searched
    today: date
    settings: dict
    revisions: list[str]         # the documents this question was allowed to use
    degraded: str                # why vector search was missing, if it was
    hits: list[dict]             # both searches, fusion and reranking, best first
    relevant: bool | None
    sent: list[str]              # chunk ids in the prompt, in order: p1, p2...
    prompt: str
    output: dict | None          # the model's own reply, before any check
    dropped: list[dict]          # claims the source check removed, and why
    status: str
    refusal_stage: str | None
    message: str
    claims: list[dict]           # what the person saw
    notices: list[str]
    seconds: dict[str, float]


def record(question: str, answer, mode: str = "current", today: date | None = None) -> Trace:
    found, today = answer.retrieval, today or date.today()
    allowed = {c.revision_id for c in found.chunks.values()} if found else set()
    return Trace(
        id=f"{datetime.now():%m%d-%H%M%S}", question=" ".join(question.split()), mode=mode, looked_back=answer.looked_back,
        today=today, settings={name: getattr(config, name) for name in SETTINGS}, revisions=sorted(allowed),
        degraded=found.degraded if found else "", hits=[asdict(h) for h in found.hits] if found else [],
        relevant=found.relevant if found else None, sent=answer.sent, prompt=answer.prompt,
        output=answer.output.model_dump() if answer.output else None,
        dropped=[{**claim.model_dump(), "why": why} for claim, why in answer.dropped],
        status=answer.status, refusal_stage=answer.refusal_stage, message=answer.message,
        claims=[asdict(c) for c in answer.claims], notices=answer.notices, seconds=answer.seconds)


def save(trace: Trace):
    """Never let record keeping stop an answer from being shown."""
    try:
        lines = config.TRACES.read_text(encoding="utf-8").splitlines() if config.TRACES.exists() else []
        config.TRACES.parent.mkdir(parents=True, exist_ok=True)
        config.TRACES.write_text("\n".join([*lines[1 - KEEP:], trace.model_dump_json()]) + "\n", encoding="utf-8")
    except OSError:
        pass


def load() -> list[Trace]:
    """Oldest first."""
    if not config.TRACES.exists():
        return []
    return [Trace(**json.loads(line)) for line in config.TRACES.read_text(encoding="utf-8").splitlines() if line.strip()]
