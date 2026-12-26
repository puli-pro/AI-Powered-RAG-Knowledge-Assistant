"""Asks the evaluation questions with the real models and reports what happened.

  python tests/evaluate.py tuning       choose the cutoffs in src/config.py from these results only
  python tests/evaluate.py regression   questions held back in an earlier round. They must still pass
  python tests/evaluate.py held_back    run once, after everything is set, and report this one
  python tests/evaluate.py leaflet      another kind of document: an insurance leaflet with a chart, a scan and merged cells

Add --retry to ask again only the questions that a service limit stopped last time.

It indexes data/raw_docs, or the leaflet, in a temporary folder, so the app's own index is not touched. It pauses
between questions because the free Gemini tier limits requests per minute.
"""
import argparse
import json
import re
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402
from src.answer import Generator, ask  # noqa: E402
from src.ingest import KnowledgeBase, parse  # noqa: E402
from src.ranking import Reranker  # noqa: E402
from src.schemas import Identity  # noqa: E402

LEAFLET = ROOT / "tests/files/health_leaflet.pdf"
LEAFLET_IDENTITY = Identity(doc_id="health-leaflet", title="Health Leaflet", category="policies", version="1",
                            effective_date="2026-04-01")
EXPECTED = {"answerable": {"answered", "answered_with_conflict"}, "conflict": {"answered_with_conflict"},
            "earlier": {"answered"},
            "off_topic": {"insufficient_evidence"}, "not_covered": {"insufficient_evidence"}}


def judge(item: dict, answer) -> dict:
    found = answer.retrieval
    hits = found.hits if found else []
    said = " ".join(c.text for c in answer.claims)
    files = {found.library.revisions[c.revision_id].file_name for c in found.passages} if found else set()
    return {
        "id": item["id"], "type": item["type"], "question": item["question"], "status": answer.status,
        "refused_at": answer.refusal_stage,
        "correct": answer.status in EXPECTED[item["type"]]
                   and all(re.search(rf"\b(?:{words})\b", said, re.I) for words in item.get("must_include", []))
                   and not any(words in said for words in item.get("must_not_include", [])),
        "source_found": item["source_file"] in files if "source_file" in item else None,
        "keywords_only": bool(found and found.degraded),
        "similarity": round(max((h.dense_score or 0 for h in hits), default=0), 3),
        "reranker": round(max((h.rerank for h in hits), default=0), 2),
        "seconds": round(sum(answer.seconds.values()), 1), "answer": said, "notices": answer.notices,
        "left_out": [f"{claim.text} ({why})" for claim, why in answer.dropped], "message": answer.message,
    }


def report(asked: list[dict]):
    rows = [r for r in asked if r["status"] != "service_error"]       # not judged: nothing was learned about them
    def count(kinds, test):
        chosen = [r for r in rows if r["type"] in kinds]
        return f"{sum(map(bool, map(test, chosen)))} of {len(chosen)}"

    has_answer, no_answer = ("answerable", "conflict", "earlier"), ("off_topic", "not_covered")
    print(f"\nRight source in the {config.MAX_PASSAGES} passages: {count(has_answer, lambda r: r['source_found'])}")
    print(f"Correct answers:                {count(has_answer, lambda r: r['correct'])}")
    print(f"Wrongly refused:                {count(has_answer, lambda r: r['status'] == 'insufficient_evidence')}")
    print(f"Correctly refused:              {count(no_answer, lambda r: r['correct'])}")
    print(f"Conflicts reported:             {count(('conflict',), lambda r: r['status'] == 'answered_with_conflict')}")
    print(f"Not judged, service limit:      {len(asked) - len(rows)}")
    print(f"Searched by keywords only:      {sum(r['keywords_only'] for r in rows)}")
    times = [r["seconds"] for r in rows if r["type"] in has_answer]
    print(f"Seconds for an answer:          median {statistics.median(times):.1f}, slowest {max(times):.1f}")
    print("\nSignal       lowest with an answer   highest off topic   cutoff now")
    for name, cutoff in (("similarity", config.DENSE_CUTOFF), ("reranker", config.RERANK_CUTOFF)):
        full = [r for r in rows if not r["keywords_only"]]
        low = min((r[name] for r in full if r["type"] in has_answer), default="-")
        high = max((r[name] for r in full if r["type"] == "off_topic"), default="-")
        print(f"{name:12} {low:>21} {high:>19} {cutoff:>12}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("split", choices=["tuning", "regression", "held_back", "leaflet"])
    parser.add_argument("--pause", type=float, default=2, help="seconds between questions")
    parser.add_argument("--retry", action="store_true", help="only questions stopped by a service limit last time")
    args = parser.parse_args()
    output = ROOT / f"data/evaluation_{args.split}.json"
    done = {}
    if args.retry:
        done = {r["id"]: r for r in json.loads(output.read_text(encoding="utf-8"))["rows"] if r["status"] != "service_error"}
    questions = [q for q in json.loads((ROOT / "tests/eval_questions.json").read_text(encoding="utf-8"))
                 if q["split"] == args.split]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        kb = KnowledgeBase(Path(folder) / "storage", Path(folder) / "parsed")
        paths = [LEAFLET] if args.split == "leaflet" else sorted((ROOT / "data/raw_docs").iterdir())
        for path in paths:
            if path.suffix.lower() in config.ALLOWED_TYPES:
                document = parse(path.read_bytes(), path.name)
                kb.add(document, LEAFLET_IDENTITY if path == LEAFLET else Identity(**document.found))
        reranker, generate, rows = Reranker(), Generator(), []
        for item in questions:
            if item["id"] in done:
                rows.append(done[item["id"]])
                continue
            row = judge(item, ask(kb, reranker, generate, item["question"]))
            rows.append(row)
            print(f"{'ok ' if row['correct'] else 'BAD'} {row['id']:4} {row['similarity']:.3f} {row['reranker']:7.2f} "
                  f"{row['question']}\n         {row['status']} {row['refused_at'] or ''} {row['answer'] or row['message']}", flush=True)
            time.sleep(args.pause)
        kb.close()

    report(rows)
    output.write_text(json.dumps({"cutoffs": [config.DENSE_CUTOFF, config.RERANK_CUTOFF], "model": config.ANSWER_MODEL,
                                  "rows": rows}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\nEvery row is in {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
