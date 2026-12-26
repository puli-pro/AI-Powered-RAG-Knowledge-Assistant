"""SQLite: the only place that decides which documents exist and which version is current."""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .schemas import Chunk, Fact, Revision

TABLES = """
CREATE TABLE IF NOT EXISTS revisions (
    revision_id TEXT PRIMARY KEY, doc_id TEXT, title TEXT, file_name TEXT, category TEXT,
    version TEXT, effective_date TEXT, sha256 TEXT, status TEXT, uploaded_at TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS one_ready_file_per_version
    ON revisions (doc_id, version) WHERE status = 'ready';
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY, revision_id TEXT, position INTEGER, page INTEGER, section TEXT,
    content_type TEXT, text TEXT, index_text TEXT, rows TEXT, origin TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS facts (
    revision_id TEXT, chunk_id TEXT, entity TEXT, label TEXT, field TEXT, value REAL, unit TEXT,
    raw_text TEXT);
"""
READY_CHUNKS = ("SELECT c.* FROM chunks c JOIN revisions r USING (revision_id) WHERE r.status = 'ready' "
                "ORDER BY revision_id, position")


@dataclass(frozen=True)
class Library:
    """Everything stored, read at one moment."""
    revisions: dict[str, Revision]
    chunks: list[Chunk]
    facts: list[Fact]
    current: set[str]
    in_force: set[str]


class Registry:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as db:
            db.executescript(TABLES)
            if "origin" not in {row["name"] for row in db.execute("PRAGMA table_info(chunks)")}:
                db.execute("ALTER TABLE chunks ADD COLUMN origin TEXT DEFAULT ''")     # an index made before scans were read

    @contextmanager
    def _open(self):
        """One connection per operation: commits on success, rolls back on any error."""
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    # ---------- Reading ----------

    def revisions(self, status: str = "ready") -> list[Revision]:
        with self._open() as db:
            return _revisions(db, status)

    def library(self, today: date | None = None) -> Library:
        """One consistent read. Used to answer a question while documents may be changing."""
        with self._open() as db:
            db.execute("BEGIN")                          # all three reads see the same state
            revisions = _revisions(db, "ready")
            chunks = [_chunk(row) for row in db.execute(READY_CHUNKS)]
            facts = [Fact(**row) for row in db.execute("SELECT * FROM facts")]
        return Library({r.revision_id: r for r in revisions}, chunks, facts,
                       usable(revisions, "current", today), usable(revisions, "audit", today))

    def chunks(self, revision_id: str | None = None) -> list[Chunk]:
        """Chunks of ready revisions only."""
        query = ("SELECT c.* FROM chunks c JOIN revisions r USING (revision_id) WHERE r.status = 'ready'"
                 + (" AND revision_id = ?" if revision_id else "") + " ORDER BY revision_id, position")
        with self._open() as db:
            return [_chunk(row) for row in db.execute(query, (revision_id,) if revision_id else ())]

    def facts(self) -> list[Fact]:
        with self._open() as db:
            return [Fact(**row) for row in db.execute("SELECT * FROM facts")]

    def searchable(self, mode: str = "current", today: date | None = None) -> set[str]:
        """Revision ids a question may use. Current is worked out here each time, never stored."""
        return usable(self.revisions(), mode, today)

    def label(self, revision: Revision, today: date | None = None) -> str:
        today = today or date.today()
        if revision.effective_date > today:
            return "scheduled"
        return "current" if revision.revision_id in self.searchable(today=today) else "superseded"

    # ---------- Writing ----------

    def stage(self, revision: Revision):
        with self._open() as db:
            _insert(db, "revisions", revision.model_dump(mode="json"), "OR REPLACE")

    def publish(self, revision_id: str, chunks: list[Chunk], extract) -> list[str]:
        """Make a staged revision visible, in one transaction. Returns the revisions it replaced."""
        with self._open() as db:
            new = db.execute("SELECT * FROM revisions WHERE revision_id = ?", (revision_id,)).fetchone()
            replaced = [row["revision_id"] for row in db.execute(
                "SELECT revision_id FROM revisions WHERE doc_id = ? AND version = ? AND status = 'ready' "
                "AND revision_id != ?", (new["doc_id"], new["version"], revision_id))]
            for old in replaced:
                _retire(db, old)
            _write_chunks(db, revision_id, chunks)
            db.execute("UPDATE revisions SET status = 'ready' WHERE revision_id = ?", (revision_id,))
            _rebuild_facts(db, extract)
        return replaced

    def replace_chunks(self, revision_id: str, chunks: list[Chunk], extract):
        with self._open() as db:
            _write_chunks(db, revision_id, chunks)
            _rebuild_facts(db, extract)

    def remove(self, revision_id: str, extract):
        with self._open() as db:
            _retire(db, revision_id)
            _rebuild_facts(db, extract)

    def forget_hidden(self):
        """Drop the records of removed and unfinished revisions."""
        with self._open() as db:
            db.execute("DELETE FROM revisions WHERE status != 'ready'")


def usable(revisions: list[Revision], mode: str = "current", today: date | None = None) -> set[str]:
    """Current means the latest version already in force. Audit means every version in force."""
    today = today or date.today()
    in_force = [r for r in revisions if r.effective_date <= today]
    if mode == "audit":
        return {r.revision_id for r in in_force}
    latest = {}
    for revision in in_force:
        if revision.doc_id not in latest or revision.order > latest[revision.doc_id].order:
            latest[revision.doc_id] = revision
    return {r.revision_id for r in latest.values()}


def _revisions(db, status: str) -> list[Revision]:
    rows = db.execute("SELECT * FROM revisions WHERE status = ?", (status,)).fetchall()
    return sorted((Revision(**row) for row in rows), key=lambda r: (r.doc_id, *r.order))


def _insert(db, table: str, values: dict, conflict: str = ""):
    names, marks = ", ".join(values), ", ".join("?" * len(values))
    db.execute(f"INSERT {conflict} INTO {table} ({names}) VALUES ({marks})", tuple(values.values()))


def _retire(db, revision_id: str):
    db.execute("UPDATE revisions SET status = 'removed' WHERE revision_id = ?", (revision_id,))
    db.execute("DELETE FROM chunks WHERE revision_id = ?", (revision_id,))


def _write_chunks(db, revision_id: str, chunks: list[Chunk]):
    db.execute("DELETE FROM chunks WHERE revision_id = ?", (revision_id,))
    for position, chunk in enumerate(chunks):
        _insert(db, "chunks", {**chunk.model_dump(), "rows": json.dumps(chunk.rows), "position": position})


def _rebuild_facts(db, extract):
    facts = extract([_chunk(row) for row in db.execute(READY_CHUNKS)])
    db.execute("DELETE FROM facts")
    for fact in facts:
        _insert(db, "facts", fact.model_dump())


def _chunk(row) -> Chunk:
    values = dict(row)
    values.pop("position")
    return Chunk(**{**values, "rows": json.loads(values["rows"])})
