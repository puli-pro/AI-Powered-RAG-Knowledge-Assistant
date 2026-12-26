"""Manage documents from the command line.

  python manage.py check FILE...     show what would be indexed, without a key or any changes
  python manage.py add FILE...       confirm the details, then index. --yes accepts what the files say,
                                     --describe asks Gemini to describe the pictures
  python manage.py list              show every version and its status
  python manage.py remove REVISION   remove one version
  python manage.py reindex           apply new chunk or model settings
  python manage.py traces            list the questions that were recorded
  python manage.py why               find the step that made the last answer wrong. It works on a copy
                                     of the index, so the app can stay open. See DEBUGGING.md
"""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

from pydantic import ValidationError

from src import config, trace
from src.chunker import count_tokens, make_chunks
from src.facts import extract_facts
from src.ingest import Describer, DocumentError, KnowledgeBase, NeedsConfirmation, describe_figures, parse
from src.schemas import Identity
from src.search import ServiceError

FIELDS = {"doc_id": "Document ID", "title": "Title", "category": "Category",
          "version": "Version", "effective_date": "Effective date (YYYY-MM-DD)"}


def ask_identity(found: dict[str, str]) -> Identity:
    """Show what the document says about itself. Enter keeps a value."""
    values = {}
    for name, label in FIELDS.items():
        while True:
            known = found.get(name, "")
            values[name] = input(f"  {label}{f' [{known}]' if known else ''}: ").strip() or known
            try:
                Identity.__pydantic_validator__.validate_assignment(
                    Identity.model_construct(), name, values[name])
                break
            except ValidationError as error:
                print(f"    {error.errors()[0]['msg']}")
    return Identity(**values)


def read(path: Path):
    def progress(page, pages, scanned):
        if scanned:
            print(f"  Reading the scan, page {page} of {pages}", file=sys.stderr)

    return parse(path.read_bytes(), path.name, progress)


def check(path: Path):
    document = read(path)
    print(f"\n{path.name}")
    for name, label in FIELDS.items():
        print(f"  {label}: {document.found.get(name) or 'not found, you will be asked'}")
    preview = {"doc_id": "preview", "title": path.stem, "category": "preview", "version": "1",
               "effective_date": "2026-01-01", **document.found}
    if document.unread:
        print(f"  No words were found on page {', '.join(map(str, document.unread))}")
    chunks = make_chunks(document.blocks, Identity(**preview), "preview")
    for chunk in chunks:
        place = f"page {chunk.page}" if chunk.page else "no pages"
        print(f"\n  [{place} | {chunk.section or 'no section'} | {chunk.content_type}{f' ({chunk.origin})' if chunk.origin else ''} | "
              f"{count_tokens(chunk.index_text)} tokens]")
        print("  " + chunk.text.replace("\n", "\n  "))
    for fact in extract_facts(chunks):
        print(f"\n  fact: {fact.label} / {fact.field} = {fact.value:g} {fact.unit}")


def add(kb: KnowledgeBase, path: Path, accept: bool = False, describe: bool = False):
    print(f"\n{path.name}")
    document = read(path)
    try:
        identity = Identity(**document.found) if accept else ask_identity(document.found)
    except ValidationError as error:
        names = ", ".join(FIELDS[str(e["loc"][0])] for e in error.errors())
        raise DocumentError(f"Missing or invalid: {names}. Add it without --yes to type the details.") from error
    if describe and document.figures and kb.situation(document, identity) != "unchanged":
        document = describe_figures(document, Describer())
    try:
        result = kb.add(document, identity)
    except NeedsConfirmation as question:
        if input(f"  {question} Replace it? [y/N] ").strip().lower() != "y":
            print("  Nothing changed.")
            return
        result = kb.add(document, identity, replace=True)
    if result.situation == "unchanged":
        print(f"  Unchanged document. Already indexed as {result.revision.revision_id}.")
    else:
        print(f"  Indexed {result.chunks} chunks as {result.revision.revision_id}, "
              f"{kb.registry.label(result.revision)}.")


# ---------- Investigating an answer ----------

INDEX_SETTINGS = {"CHUNK_TOKENS", "HEADER_TOKENS", "OVERLAP_TOKENS", "ATTACHED_TOKENS"}


def change_settings(pairs: list[str]) -> bool:
    """Try other settings for this run only. Returns whether the copied index must be rebuilt."""
    for pair in pairs:
        name, _, value = pair.partition("=")
        if name not in trace.SETTINGS or name.startswith("EMBEDDING"):
            raise ValueError(f"{name} cannot be changed here. Choose from: "
                             + ", ".join(n for n in trace.SETTINGS if not n.startswith("EMBEDDING")))
        setattr(config, name, type(getattr(config, name))(value))
    return any(pair.partition("=")[0] in INDEX_SETTINGS for pair in pairs)


def why(args) -> int:
    from src.answer import Generator, ask
    from src.diagnose import diagnose, prove
    from src.ranking import Reranker

    recorded = trace.load()
    if args.id:
        recorded = [t for t in recorded if t.id == args.id]
    if not args.question and not recorded:
        print("No such record. Ask in the app first, or write the question after \"why\".", file=sys.stderr)
        return 1
    rebuild = change_settings(args.set)
    originals = [p for p in sorted((config.DATA_DIR / "raw_docs").glob("*")) if p.suffix.lower() in config.ALLOWED_TYPES]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        copy = Path(folder)
        for source in (config.STORAGE_DIR, config.PARSED_DIR):
            shutil.copytree(source, copy / source.name, ignore=shutil.ignore_patterns(".lock"))
        kb = KnowledgeBase(copy / config.STORAGE_DIR.name, copy / config.PARSED_DIR.name)
        try:
            if rebuild:
                kb.reindex()
            if args.question or args.set:                # ask now
                question = args.question or recorded[-1].question
                mode = "audit" if args.all_versions else "current" if args.question else recorded[-1].mode
                record = trace.record(question, ask(kb, Reranker(), Generator(), question, mode), mode)
            else:                                        # use what really happened
                record = recorded[-1]
            report = diagnose(kb, record, args.expect, args.file, originals)
            show(record, report, args)
            if report.cause:
                more = "".join(f' --file "{path}"' for path in args.file) + "".join(f" --set {pair}" for pair in args.set)
                print(f"\nREPRODUCE  .venv\\Scripts\\python manage.py why '{record.question.replace(chr(39), chr(39) * 2)}' --expect '{args.expect}'{more}")
            if args.prove and report.chunks:
                chunks = [c for c in kb.registry.chunks() if c.chunk_id in report.chunks][:config.MAX_PASSAGES]
                reply = prove(Generator(), record, chunks)
                print("\nPROOF  The model was asked again with only the right passage.")
                print("  It replied: " + ("; ".join(c.text for c in reply.claims) if reply.evidence_sufficient and reply.claims
                                          else "the passage does not contain the answer"))
        finally:
            kb.close()
    return 0


def show(record, report, args):
    print(f"\nQUESTION  {record.question}\n  record {record.id}, asked on {record.today:%d %B %Y}")
    print(f"ANSWER    {record.status}" + (f", refused at {record.refusal_stage}" if record.refusal_stage else "")
          + (f"\n  {record.message}" if record.message else ""))
    for number, source in enumerate(report.sources, start=1):
        print(f"  {number}. {source['text']}\n     quote: \"{source['quote']}\"\n     from:  {source['citation']}  {source['chunk_id']}\n     check: {source['check']}")
    for dropped in record.dropped:
        print(f"  left out: {dropped['text']} ({dropped['why']})")
    if report.steps:
        print("\nFOLLOWING THE EXPECTED WORDS")
        for step in report.steps:
            print(f"  {step.state:4}  {step.name:16} {step.evidence}\n{'':25}{step.code}")
    if cause := report.cause:
        print(f"\nROOT CAUSE  {cause.step}\n  What:    {cause.what}\n  Why:     {cause.why}\n  Code:    {cause.code}"
              f"\n  Fix:     {cause.fix}\n  Prevent: {cause.prevent}")
    elif report.steps:
        print("\nThe expected words reached the answer. If the answer is still wrong, look at the other statements above and their quotes.")
    else:
        print('\nTo find the cause, say what the right answer contains: --expect \'Growth; $4,500\'')
    if args.prompt:
        print("\nPASSAGES  best first, * was sent to the model")
        for hit in record.hits:
            print(f"  {'*' if hit['chunk_id'] in record.sent else ' '} {hit['chunk_id']:42} vector {hit['dense_rank'] or '-':>3}  "
                  f"keyword {hit['bm25_rank'] or '-':>3}  fused {hit['rrf']:.4f}  rerank {hit['rerank']:7.2f}")
        print(f"\nPROMPT\n{record.prompt or '(the model was not asked)'}\n\nREPLY\n{record.output}")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "add"):
        command = commands.add_parser(name)
        command.add_argument("files", nargs="+", type=Path)
        if name == "add":
            command.add_argument("--yes", action="store_true", help="accept the details in each file without asking")
            command.add_argument("--describe", action="store_true", help="send the pictures to Gemini for a description")
    commands.add_parser("list")
    commands.add_parser("remove").add_argument("revision")
    commands.add_parser("reindex")
    commands.add_parser("traces")
    command = commands.add_parser("why", help="find the step that made an answer wrong")
    command.add_argument("question", nargs="?", default="", help="ask this now. Without it, the last recorded answer is used")
    command.add_argument("--expect", default="", help="words the right answer has, in single quotes: 'Growth; $4,500'")
    command.add_argument("--file", action="append", default=[], type=Path, help="the original document that holds the right answer")
    command.add_argument("--id", help="a record from the traces command")
    command.add_argument("--all-versions", action="store_true", help="search replaced versions too")
    command.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="ask again with another setting, on a copy")
    command.add_argument("--prompt", action="store_true", help="also show every passage, the exact prompt and the raw reply")
    command.add_argument("--prove", action="store_true", help="also ask the model with only the right passage")
    args = parser.parse_args()

    if args.command == "traces":
        for t in trace.load():
            print(f"{t.id}  {t.status:24} {t.question}")
        return 0

    kb, failed = None, False
    try:
        if args.command == "why":
            return why(args)
        if args.command != "check":
            kb = KnowledgeBase()
        if args.command in ("check", "add"):
            for path in args.files:                      # one bad file does not stop the others
                try:
                    check(path) if args.command == "check" else add(kb, path, args.yes, args.describe)
                except (DocumentError, ServiceError, OSError) as error:
                    print(f"  Not indexed. {error}", file=sys.stderr)
                    failed = True
        elif args.command == "list":
            for r in kb.registry.revisions():
                print(f"{kb.registry.label(r):11} {r.revision_id:44} {r.effective_date}  {r.title}")
            for revision_id in kb.missing_vectors():
                print(f"Needs reindex: {revision_id}", file=sys.stderr)
        elif args.command == "remove":
            if args.revision not in {r.revision_id for r in kb.registry.revisions()}:
                print("No such revision. Use the full id from the list command.", file=sys.stderr)
                return 1
            kb.remove(args.revision)
            print("Removed.")
        else:
            print(f"Reindexed {kb.reindex()} documents.")
    except (ServiceError, DocumentError, ValueError, FileNotFoundError) as error:
        print(error, file=sys.stderr)
        failed = True
    finally:
        if kb:
            kb.close()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
