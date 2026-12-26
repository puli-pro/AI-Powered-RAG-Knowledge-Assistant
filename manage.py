"""Manage documents from the command line.

  python manage.py check FILE...     show what would be indexed, without a key or any changes
  python manage.py add FILE...       confirm the details, then index. --yes accepts what the files say,
                                     --describe asks Gemini to describe the pictures
  python manage.py list              show every version and its status
  python manage.py remove REVISION   remove one version
  python manage.py reindex           apply new chunk or model settings
"""
import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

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
    args = parser.parse_args()

    kb, failed = None, False
    try:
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
    except ServiceError as error:
        print(error, file=sys.stderr)
        failed = True
    finally:
        if kb:
            kb.close()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
