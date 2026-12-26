"""Finds the step that made an answer wrong.

The idea: name what the right answer should contain, then follow those words through every step in
the order the code runs them. The first step that receives them and does not pass them on is the
cause. Each step is judged on what is really stored or was really recorded, never on a guess.

  file -> parsed -> chunks -> index -> versions -> two searches -> fusion -> reranker
       -> relevance check -> prompt -> model -> source check -> answer

Nothing here changes a document, an index or an answer.
"""
import difflib
import hashlib
import inspect
import re
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from . import answer, chunker, config, ingest, layout, parser, ranking, registry, scan, search, verify
from .gemini import Gemini, ServiceError
from .schemas import Chunk, Identity, ParsedDocument, Revision
from .trace import SETTINGS, Trace

OK, LOST, NOTE = "ok", "LOST", "note"


@dataclass
class Step:
    name: str
    state: str                   # ok, LOST, or note: worth knowing, but it did not lose the answer
    evidence: str
    code: str


@dataclass
class Cause:
    step: str
    what: str                    # what happened, with the numbers that show it
    why: str                     # why the code behaves like this
    code: str
    fix: str
    prevent: str


@dataclass
class Report:
    steps: list[Step] = field(default_factory=list)
    cause: Cause | None = None
    sources: list[dict] = field(default_factory=list)    # where each statement in the answer came from
    chunks: list[str] = field(default_factory=list)      # the chunks that hold the expected words


def where(thing) -> str:
    """The file and line of a function, read from the code itself so it cannot go out of date."""
    thing = inspect.unwrap(thing)
    path = Path(inspect.getsourcefile(thing))
    return f"src/{path.name}:{inspect.getsourcelines(thing)[1]} {thing.__qualname__}"


# ---------- Comparing words ----------

def plain(text: str) -> str:
    return re.sub(r"(?<=\d),(?=\d)", "", verify.plain(text))


def parts_of(expected: str) -> list[str]:
    """"Growth; $4,500" means both must be found together."""
    parts = [plain(part) for part in expected.split(";") if part.strip()]
    if not parts:
        raise ValueError("Say what the right answer should contain.")
    return parts


def holds(text: str, parts: list[str]) -> bool:
    """Are all the parts in this text? "500" is not found inside "4,500" or "500.50"."""
    text = plain(text)
    return all(re.search((r"(?<![\d.])" if p[0].isdigit() else "") + re.escape(p) + (r"(?!\d|\.\d)" if p[-1].isdigit() else ""), text)
               for p in parts)


def closest(text: str, parts: list[str]) -> str:
    """The line most like what was expected, to show a misread letter or a cell in the wrong row."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    wanted = " ".join(parts)
    best = max(lines, key=lambda line: difflib.SequenceMatcher(None, wanted, plain(line)).ratio(), default="")
    return best[:160]


# ---------- The file itself ----------

@dataclass
class Source:
    """An original file, read again without our parser, as an independent witness."""
    path: Path
    data: bytes
    pages: dict[int | None, str]
    scans: set[int]
    rows: dict[int | None, list[str]] = field(default_factory=dict)     # words that stand level with each other

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.data).hexdigest()


def open_source(path: Path) -> Source:
    data = path.read_bytes()
    if path.suffix.lower() != ".pdf":
        return Source(path, data, {None: data.decode("utf-8-sig", errors="replace")}, set())
    pages, scans, rows = {}, set(), {}
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        for number, page in enumerate(pdf, start=1):
            pages[number] = page.get_text()
            level = [{"text": w[4], "size": w[3] - w[1], "box": pymupdf.Rect(w[:4])} for w in page.get_text("words")]
            rows[number] = [" ".join(w["text"] for w in row) for row in layout.in_rows(level)]
            if parser._is_scan(page):
                scans.add(number)
    return Source(path, data, pages, scans, rows)


def _lost_in_parsing(source: Source, parts: list[str]) -> tuple[str, str, str]:
    """Run the parser's own steps one at a time. Returns (what happened, why, code)."""
    if source.path.suffix.lower() != ".pdf":
        return ("The words are in the file but in no parsed block.", "The text and Markdown reader split or dropped them.",
                where(parser._parse_text))

    def text(item):
        return "\n".join(" | ".join(row) for row in item["rows"]) if item["kind"] == "table" else item["text"]

    def held(pages):
        return [n for n, items in enumerate(pages, start=1) if holds("\n".join(map(text, items)), parts)]

    with pymupdf.open(stream=source.data, filetype="pdf") as pdf:
        logos, pages = parser._repeated_pictures(pdf), []
        for page in pdf:
            parser._set_upright(page)
            pages.append(parser._read_scan(page) if parser._is_scan(page) else parser._read_page(page, logos))
    wanted = [n for n, words in source.pages.items() if holds(words, parts)] or sorted(source.scans) or list(source.pages)
    if not held(pages):
        read = "\n".join(text(item) for n in wanted for item in pages[n - 1])
        near = f'Page {", ".join(map(str, wanted))}. The closest line that was read is: "{closest(read, parts)}"'
        if set(wanted) <= source.scans:
            return (f"The words were not recognised in the scanned picture. {near}",
                    "A scan has no text, so the letters are recognised by software, which can misread or miss them.", where(scan.read_page))
        return (f"The page has the words, but reading its layout lost them. {near}",
                "Lines, tables, figures and page numbers are separated by position on the page. Unusual layouts can "
                "put words in the wrong place, or take them for something else.", where(parser._read_page))
    if not held(parser._drop_repeated_lines(pages)):
        return ("The line was removed as a repeated header or footer.",
                f"A line in the page margin of {config.REPEAT_SHARE:.0%} of the pages is kept once, and only if it says something new.",
                where(parser._drop_repeated_lines))
    first = [i["text"] for i in pages[0] if i["kind"] == "line"]
    used = parser.read_header_block(first)[1]
    if holds("\n".join(first[i] for i in used), parts):
        return ("The words are in the identity lines at the top of the document.",
                "Those lines become the title, version and date. They are not stored as text to search.", where(parser.read_header_block))
    return ("Every word was read, but they ended up in different blocks. No single passage can hold them all.",
            "Headings, paragraphs and tables become separate blocks. This is normal if the answer really stands in two places. "
            "If it stands in one place on the page, the block was cut wrongly.", where(parser._pdf_blocks))


# ---------- The investigation ----------

def diagnose(kb, trace: Trace, expected: str = "", files: list[Path] = (), library_files: list[Path] = ()) -> Report:
    """files: the document that should hold the answer, if known. Then only that document is followed.
    library_files: other originals at hand, used when no file is named."""
    report = Report()
    named = [open_source(path) for path in files]
    sources = named or [open_source(path) for path in library_files]
    library = kb.registry.library(trace.today)
    originals = sources + [open_source(path) for path in library_files if named]
    report.sources = [_origin(claim, library, originals) for claim in trace.claims]
    changed = {n: v for n, v in trace.settings.items() if n in SETTINGS and v != getattr(config, n)}
    if changed:
        report.steps.append(Step("Settings", NOTE, "Changed since this question was asked: " + ", ".join(
            f"{n} was {v}, now {getattr(config, n)}" for n, v in changed.items()), "src/config.py"))
    if expected.strip():
        _follow(kb, trace, parts_of(expected), sources, library, report, bool(named))
    return report


def _follow(kb, trace: Trace, parts: list[str], sources: list[Source], library, report: Report, only_these: bool = False):
    def passed(name, evidence, code):
        report.steps.append(Step(name, OK, evidence, code))

    def noted(name, evidence, code):
        report.steps.append(Step(name, NOTE, evidence, code))

    def lost(name, what, why, code, fix, prevent):
        report.steps.append(Step(name, LOST, what, code))
        report.cause = Cause(name, what, why, code, fix, prevent)

    revisions: dict[str, Revision] = library.revisions
    ready = {r.sha256: r for r in revisions.values()}

    # 1. The file
    in_file = [s for s in sources if any(holds(t, parts) for t in s.pages.values())]
    unsure = [s for s in sources if s.scans and s not in in_file]          # a picture cannot be checked by a second reader
    parsed = {r.revision_id: _parsed(kb, r) for r in revisions.values()}
    chosen = {ready[s.sha256].revision_id for s in sources if s.sha256 in ready} if only_these else set(revisions)
    in_parsed = {rid for rid, document in parsed.items() if document and rid in chosen and any(holds(_block_text(b), parts) for b in document.blocks)}
    where_from = "The original file, read again without our parser"
    if in_file:
        pages = [f"{s.path.name}" + (f" page {', '.join(str(n) for n, t in s.pages.items() if n and holds(t, parts))}" if None not in s.pages else "")
                 for s in in_file]
        passed("1. File", f"The words are in {'; '.join(pages)}.", where_from)
        if not any(s.sha256 in ready for s in in_file):
            return lost("2. Indexed", f"{', '.join(s.path.name for s in in_file)} has the answer but is not in the index.",
                        "The assistant only knows documents that were added. It cannot say that a newer or missing file exists.",
                        where(ingest.KnowledgeBase.add), "Add the document, then ask again.",
                        "Compare a list of the files you expect with \"manage.py list\" before a demo or release.")
    elif unsure and not in_parsed:
        noted("1. File", f"{', '.join(s.path.name for s in unsure)} has scanned pages. Only a person can say what they show, so look at the page.", where_from)
    elif sources and not in_parsed:
        near = max((closest(t, parts) for s in sources for t in s.pages.values()), default="",
                   key=lambda line: difflib.SequenceMatcher(None, " ".join(parts), plain(line)).ratio())
        return lost("1. File", f'The words are not in {", ".join(s.path.name for s in sources)}. The closest line is: "{near}"',
                    "Either the document does not say this, it says it in other words, or the words are part of a picture.",
                    "The document, not the code", "Check the page by eye. If the document says it differently, use its own words.",
                    "Nothing to fix in the code if the document does not contain the answer: a refusal is then the right reply.")
    elif not sources:
        noted("1. File", "The original file was not found, so the parser could not be checked against it. Name it with --file.", where_from)

    # 2. The parsed document
    code = where(parser.parse)
    if not in_parsed:
        suspects = [s for s in in_file or unsure if s.sha256 in ready]
        if not suspects:
            return lost("2. Parsed", "No indexed document contains these words, and there was no file to compare with.",
                        "The words were never read from any document, or are written differently.", code,
                        "Run again with --file and the original PDF.", "Keep the original of every document you add.")
        fresh = parser.parse(suspects[0].data, suspects[0].path.name)
        if any(holds(_block_text(b), parts) for b in fresh.blocks):
            return lost("2. Parsed", "The stored copy lacks these words, but reading the file again finds them.",
                        "The document was added with an older version of the parser. Reindex reuses the stored reading, so it does not help.",
                        where(ingest.KnowledgeBase.reindex), "Remove the document and add it again.",
                        "Store a parser version with each document, and flag documents that were read by an older one.")
        what, why, code = _lost_in_parsing(suspects[0], parts)
        return lost("2. Parsed", what, why, code, "Run \"manage.py check FILE\" to see every block, then correct the function named here.",
                    "Add this page to tests/files with its expected text, so the same layout is tested from now on.")
    passed("2. Parsed", "The words are in the stored reading of " + _names(in_parsed, revisions) + ".", code)

    # 3. The chunks
    held = {c.chunk_id: c for c in library.chunks if c.revision_id in chosen and holds(c.index_text, parts)}
    report.chunks = list(held)
    code = where(chunker.make_chunks)
    if not held:
        return lost("3. Chunks", "One block holds the words, but they were split between two chunks.",
                    f"A chunk holds at most {config.CHUNK_TOKENS} tokens and overlaps the one before by at most {config.OVERLAP_TOKENS}, "
                    "so facts that stand far apart in a long block are separated.", code,
                    "Raise CHUNK_TOKENS or OVERLAP_TOKENS in src/config.py, then run \"manage.py reindex\".",
                    "Add the question to tests/eval_questions.json with its source, and check retrieval after every chunk change.")
    rows = [c for c in held.values() if c.content_type != "table" or len(parts) == 1 or any(holds(line, parts) for line in c.text.split("\n"))]
    split = [s for s in in_file if s.sha256 in ready and any(holds(row, parts) for level in s.rows.values() for row in level)]
    if not rows and split:                               # on the page they share a line, in our table they do not
        report.steps.pop()                               # the words were read, but not into the right places
        return lost("2. Parsed", f"On the page these words stand on one line, but the stored table has them in different rows: "
                    f'"{closest(next((c for c in held.values() if c.revision_id in trace.revisions), next(iter(held.values()))).text, parts)}"',
                    "A cell was put in the wrong row while the table was read. Later steps cannot notice this: they compare the answer with "
                    "the stored text, and the stored text is what is wrong.", where(parser._table_cells),
                    "Run \"manage.py check FILE\" and compare the table with the page. Then correct how its cells are read.",
                    "Add this table to tests/files. For documents with prices, compare the stored rows with the page before publishing.")
    if rows:
        passed("3. Chunks", f"Held by {_ids(held)}.", code)
    else:
        noted("3. Chunks", f"Held by {_ids(held)}, but on different lines of the table. A merged cell can leave a row without its name, so check the table by eye.",
              where(parser._table_cells))

    # 4. The index
    problem = _index_problem(kb, held, parsed, revisions)
    code = where(search.VectorIndex.add)
    noted("4. Index", problem, code) if problem else passed("4. Index", "Every one of these chunks has a vector made from its present text.", code)

    # 5. Versions
    alive, code = {cid for cid, c in held.items() if c.revision_id in trace.revisions}, where(registry.usable)
    if not trace.hits and trace.status == "service_error":
        return lost("6. Search", f"The question was never searched: {trace.message}", "The embedding service failed and no keyword matched either.",
                    where(Gemini._call), "Wait or check the key, then ask again.", "An outage is reported as an outage, never as \"not in the documents\".")
    if not alive:
        reasons = [f"{revisions[rid].revision_id} is {kb.registry.label(revisions[rid], trace.today)}" for rid in {c.revision_id for c in held.values()}]
        return lost("5. Versions", f"Only documents that this question could not use have the answer: {'; '.join(reasons)}.",
                    "The default mode searches only the latest version in force on the day. It is worked out from the effective date, "
                    "then the version number. Wrong details on a document hide it or hide the newer one.", code,
                    "Check the version and effective date with \"manage.py list\". If the older text is really wanted, choose \"All versions\".",
                    "Confirm the identity lines when adding a document. They decide which text may be used.")
    passed("5. Versions", f"Usable in {'all versions' if trace.mode == 'audit' or trace.looked_back else 'current versions'}: "
           + _names({held[c].revision_id for c in alive}, revisions) + ".", code)

    # 6. The two searches, 7. Fusion
    if trace.degraded:
        noted("6. Search", f"Only keyword search ran: {trace.degraded}", where(Gemini._call))
    hits, seen = {h["chunk_id"]: h for h in trace.hits}, trace.settings
    ranks = _full_ranks(kb, trace, alive)
    places = "; ".join(f"{_short(cid)} is {ranks[cid]}" for cid in sorted(alive))
    if not alive & hits.keys() and trace.degraded:
        return lost("6. Search", f"Search by meaning did not run: {trace.degraded} Keyword search alone missed it: {places}.",
                    "The question must be embedded by the online service first. Without that, only exact words can match.",
                    where(Gemini._call), "Wait for the limit to reset, or check the key, then ask again. The document and the index are not at fault.",
                    "Index documents before a demo, and ask the likely questions once: their vectors are then kept in data/embeddings.sqlite3.")
    if not alive & hits.keys():
        limit = seen["TOP_K"]
        merged = any(rank and rank <= limit for cid in alive for rank in ranks[cid].numbers)
        if merged:
            return lost("7. Fusion", f"A search found it, but it fell outside the merged list of {seen['RERANK_LIMIT']}: {places}.",
                        "Reciprocal rank fusion rewards chunks that both searches like. One found by a single search can drop out.",
                        where(ranking.fuse), "Raise RERANK_LIMIT in src/config.py. Each extra passage costs reranking time.",
                        "Track how often the right source is in the merged list, separately from the final five.")
        return lost("6. Search", f"Neither search put it in its first {limit}: {places}.",
                    f"Each search passes on only its best {limit} (TOP_K). Keyword search needs shared words, and search by meaning puts "
                    "a passage lower when it covers several topics or uses very different language.", where(ranking.retrieve),
                    "Compare the question with the passage. Raise TOP_K, or make smaller chunks so that one topic does not hide another.",
                    "Add the question to tests/eval_questions.json and measure how often the right source is found.")
    alive &= hits.keys()
    passed("6. Search", places + ".", where(ranking.retrieve))
    passed("7. Fusion", f"In the merged list of {len(hits)}.", where(ranking.fuse))

    # 8. Reranker
    order = list(hits)
    kept = {cid for cid in alive if hits[cid]["kept"]}
    detail = "; ".join(f"{_short(cid)} is #{order.index(cid) + 1} with {hits[cid]['rerank']:.2f}" for cid in alive)
    cut = seen["MAX_PASSAGES"]
    code = where(ranking.Reranker.score)
    added = alive & set(trace.sent) - kept
    if not kept and not added:
        place = min(order.index(c) for c in alive) + 1
        last = min((h["rerank"] for h in trace.hits if h["kept"]), default=0)
        return lost("8. Reranker", f"It was found, but {detail}, and only {cut} passages are sent. The lowest score sent was {last:.2f}.",
                    "The reranker compares the question with each passage and can prefer one that repeats the question's words over one that answers it.",
                    code, f"Raising MAX_PASSAGES to {place} would include it. Test it with --set before keeping it." if place <= 2 * cut else
                    f"At #{place} a larger MAX_PASSAGES is not the answer. The reranker disagrees with the searches, so compare its order with "
                    "theirs (--prompt), and try another RERANKER_MODEL.",
                    "Measure the right source at two points, before and after reranking, so this kind of loss shows on its own.")
    passed("8. Reranker", f"{detail}." + (" Added because documents disagree about it." if added and not kept else ""), code)

    # 9. Relevance check
    code = where(ranking.retrieve)
    if trace.refusal_stage == "relevance":
        dense, best = max((h["dense_score"] or 0) for h in trace.hits), max(h["rerank"] for h in trace.hits)
        return lost("9. Relevance", f"The right passage was in the list, but the question was judged off topic: similarity {dense:.3f} is under "
                    f"{seen['DENSE_CUTOFF']} and reranker {best:.2f} is under {seen['RERANK_CUTOFF']}.",
                    "Check 1 refuses without asking the model when both scores are low. The cutoffs were set from a small set of questions about other documents.",
                    code, "Lower DENSE_CUTOFF or RERANK_CUTOFF, but only after checking that off-topic questions are still refused.",
                    "Set the cutoffs again with tests/evaluate.py whenever the documents or models change.")
    passed("9. Relevance", "The question was judged to be about the documents.", code)

    # 10. The prompt
    alive &= set(trace.sent)
    if not alive:
        return lost("10. Prompt", "It was kept, but it is not in the text the model was sent.", "The context builder left it out.",
                    where(answer._context), "Compare the passages kept with the prompt (--prompt).", "This should not happen. Add a test for this question.")
    names = {cid: f"p{n}" for n, cid in enumerate(trace.sent, start=1)}
    passed("10. Prompt", f"The model was sent {len(trace.sent)} passages. The words are in {', '.join(sorted(names[c] for c in alive))}.", where(answer._prompt))

    # 11. The model
    code = where(answer.Generator)
    if trace.output is None:
        return lost("11. Model", f"The model gave no usable reply: {trace.message}", "The service failed, or its reply did not fit the required form.",
                    where(Gemini._call), "Ask again. Nothing is wrong with the document or the search.", "Service failures are shown as failures, never as answers.")
    claims = trace.output["claims"]
    said = [c for c in claims if holds(f"{c['text']}\n{c['quote']}", parts)]
    if not said:
        right, used = ", ".join(sorted(names[c] for c in alive)), sorted({c["chunk_id"].strip() for c in claims})
        if not claims or not trace.output["evidence_sufficient"]:
            what = f"The model was given the answer in {right} but replied that the passages do not contain it."
        elif set(used) & {names[c] for c in alive}:
            what = f"The model used the right passage ({right}) but did not state this fact."
        else:
            what = f"The model was given the answer in {right} but used {', '.join(used)} instead."
        return lost("11. Model", what, "Everything before this step worked. The model chose or read the passages wrongly. The source check cannot "
                    "catch this, because it proves that a statement matches its quote, not that it is the best answer.", code,
                    "Run again with --prove: the model is given only the right passage. If it then answers, the other passages distracted it. "
                    "If it still fails, change the rules or the model.",
                    "Add the question to tests/eval_questions.json, then change RULES or ANSWER_MODEL and rerun the evaluation.")
    passed("11. Model", f'It replied: "{said[0]["text"]}" from {said[0]["chunk_id"]}.', code)

    # 12. The source check, 13. The answer
    shown = [c for c in trace.claims if holds(f"{c['text']}\n{c['quote']}", parts)]
    code = where(verify.problem_with)
    if not shown:
        reasons = [d["why"] for d in trace.dropped if holds(f"{d['text']}\n{d['quote']}", parts)]
        if reasons:
            return lost("12. Source check", f'The model was right, but its statement was removed: {reasons[0]}. Its quote was "{said[0]["quote"]}".',
                        "A statement is shown only if its quote, numbers, periods and plan names match the passage exactly. A correct statement "
                        "with a loose quote is removed too. The check prefers a missing answer to an unproved one.", code,
                        "Compare the quote with the passage. If the wording is the model's own, tighten RULES. If the check is too strict, change it and add a test.",
                        "Count the statements the check removes. A rise means the model or the documents changed.")
        return lost("12. Source check", "The model's statement was replaced by the value from the document that has priority: "
                    + "; ".join(c["text"] for c in trace.claims), "When two current documents disagree, FIELD_AUTHORITY in src/config.py decides which one wins.",
                    where(answer._corrections), "If the wrong document wins, correct its category or FIELD_AUTHORITY.",
                    "Fix the disagreement in the documents themselves. The answer names both.")
    passed("12. Source check", "The statement matches its quote, and the quote is in the passage.", code)
    passed("13. Answer", f'Shown: "{shown[0]["text"]}"', where(answer.ask))


# ---------- Evidence ----------

def _parsed(kb, revision: Revision) -> ParsedDocument | None:
    path = kb._cache_path(revision)
    return ParsedDocument.model_validate_json(path.read_text(encoding="utf-8")) if path.exists() else None


def _block_text(block) -> str:
    rows = [chunker._row_sentence(block.columns, row) for row in block.rows]
    return "\n".join([block.section or "", block.caption, block.text, *rows, *block.notes, *block.links])


def _index_problem(kb, held: dict[str, Chunk], parsed: dict, revisions: dict[str, Revision]) -> str:
    missing = [cid for cid in held if cid not in kb.vectors.chunk_ids()]
    if missing:
        return f"No vector is stored for {_ids(missing)}, so only keyword search can find it. Run \"manage.py reindex\"."
    wrong = [cid for cid, chunk in held.items() if (match := kb.vectors.matches(chunk)) is not None and match < 0.999]
    if wrong:
        return f"The stored vector of {_ids(wrong)} was not made from its present text. Run \"manage.py reindex\"."
    for rid in {c.revision_id for c in held.values()}:
        if document := parsed[rid]:
            identity = Identity(**revisions[rid].model_dump(include=set(Identity.model_fields)))
            now = {c.chunk_id: c.index_text for c in chunker.make_chunks(document.blocks, identity, rid)}
            if any(now.get(cid) != c.index_text for cid, c in held.items() if c.revision_id == rid):
                return f"{rid} was chunked with other settings or older code. Run \"manage.py reindex\"."
    return ""


@dataclass
class Rank:
    vector: int | None
    similarity: float | None
    keyword: int | None
    total: int

    @property
    def numbers(self):
        return self.vector, self.keyword

    def __str__(self):
        vector = f"#{self.vector} by meaning ({self.similarity:.3f})" if self.vector else "not searched by meaning"
        return f"{vector} and {f'#{self.keyword} by keywords' if self.keyword else 'shares no keyword'}, of {self.total}"


def _full_ranks(kb, trace: Trace, wanted: set[str]) -> dict[str, Rank]:
    """Where these chunks stand among all of them, not only the first 20."""
    allowed = set(trace.revisions)
    total = sum(c.revision_id in allowed for c in kb.keywords.chunks)
    try:
        dense = {cid: (n, score) for n, (cid, score) in enumerate(kb.vectors.search(trace.question, allowed, total), start=1)}
    except ServiceError:
        dense = {h["chunk_id"]: (h["dense_rank"], h["dense_score"]) for h in trace.hits if h["dense_rank"]}
    sparse = {cid: n for n, (cid, _) in enumerate(kb.keywords.search(trace.question, allowed, total), start=1)}
    return {cid: Rank(*dense.get(cid, (None, None)), sparse.get(cid), total) for cid in wanted}


def _origin(claim: dict, library, sources: list[Source]) -> dict:
    """Trace one statement backwards: answer, quote, chunk, page, original file."""
    chunk = next((c for c in library.chunks if c.chunk_id == claim["chunk_id"]), None)
    if not chunk:
        return {**claim, "check": "This passage has since been removed or reindexed."}
    revision = library.revisions[chunk.revision_id]
    source = next((s for s in sources if s.sha256 == revision.sha256), None)
    if chunk.origin == "described":
        check = "These are an AI's words about a picture, not the document's own."
    elif not source:
        check = "The original file was not found, so the page could not be compared."
    elif chunk.page in source.scans or chunk.origin:
        check = "Read from a picture. Compare the numbers with the page by eye."
    else:
        page = set(search.tokenize(source.pages.get(chunk.page, "")))
        extra = [w for w in search.tokenize(claim["quote"].replace(layout.CHART_VALUE, "")) if w not in page and w != "link"]
        check = (f"NOT on the page: {', '.join(extra)}. The parser or the chunker changed the text." if extra
                 else "Every word of the quote is on the page.")
        if not extra and chunk.page and chunk.content_type == "table" and layout.CHART_VALUE not in chunk.text and (apart := _different_row(source, chunk, claim["quote"])):
            check += f' But "{apart}" stands beside the name of another row. Check the table by eye.'
    return {**claim, "check": check}


def _different_row(source: Source, chunk: Chunk, quote: str) -> str:
    """A cell of the quoted row that stands level with another row's name, which means the table was read wrongly."""
    row = next((r for r in chunk.rows if r.get("") and r[""] in quote), None)
    if not row:
        return ""
    with pymupdf.open(stream=source.data, filetype="pdf") as pdf:
        page = pdf[chunk.page - 1]
        names = page.search_for(row[""])
        others = [box for r in chunk.rows if r.get("") and r[""] != row[""] for box in page.search_for(r[""])]
        for cell in (value for name, value in row.items() if name and value and value in quote):
            found = page.search_for(cell)
            if found and not _level(names, found) and _level(others, found):
                return cell
    return ""


def _level(some: list, others: list) -> bool:
    return any(min(a.y1, b.y1) > max(a.y0, b.y0) for a in some for b in others)


def prove(generate, trace: Trace, chunks: list[Chunk]) -> "answer.ModelOutput":
    """Ask again with only the right passage. This separates "could not" from "was distracted"."""
    return generate(answer._prompt(trace.question, {f"p{n}": c for n, c in enumerate(chunks, start=1)}, []))


def _short(chunk_id: str) -> str:
    """"rate-card@2#9906b9b4#c003" reads as "rate-card@2 c003"."""
    return f"{chunk_id.split('#')[0]} {chunk_id.split('#')[-1]}"


def _ids(chunk_ids) -> str:
    return ", ".join(sorted(chunk_ids))


def _names(revision_ids, revisions) -> str:
    return ", ".join(sorted(f"{revisions[r].file_name} (version {revisions[r].version})" for r in revision_ids))
