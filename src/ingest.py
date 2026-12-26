"""Adding, correcting and removing documents without ever showing a half-finished index."""
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from . import config
from .chunker import make_chunks
from .facts import extract_facts
from .parser import DocumentError, parse
from .registry import Registry
from .schemas import Identity, ParsedDocument, Revision
from .search import GeminiEmbedder, KeywordIndex, VectorIndex
from .vision import Describer, describe_figures

Situation = Literal["unchanged", "new_document", "new_version", "correction"]


@dataclass
class Result:
    situation: Situation
    revision: Revision
    chunks: int
    replaced: list[str]


class NeedsConfirmation(Exception):
    """This version already exists with different content. The user must agree to replace it."""


class KnowledgeBase:
    def __init__(self, storage: Path = config.STORAGE_DIR, parsed: Path = config.PARSED_DIR, embedder=None):
        self.parsed_dir = parsed
        self.registry = Registry(storage / "registry.sqlite3")
        self.vectors = VectorIndex(storage / "qdrant", embedder or GeminiEmbedder())
        self._lock = threading.RLock()                   # one change at a time
        self._delete_hidden()                            # left over from an interrupted upload
        self._refresh_keywords()
        self.needs_reindex = self.missing_vectors()

    def close(self):
        self.vectors.close()

    # ---------- Uploading ----------

    def situation(self, document: ParsedDocument, identity: Identity) -> Situation:
        ready = self.registry.revisions()
        if any(r.sha256 == document.sha256 for r in ready):
            return "unchanged"
        same = [r for r in ready if r.doc_id == identity.doc_id]
        if any(r.version == identity.version for r in same):
            return "correction"
        return "new_version" if same else "new_document"

    def add(self, document: ParsedDocument, identity: Identity, replace: bool = False) -> Result:
        with self._lock:
            situation = self.situation(document, identity)
            if situation == "unchanged":
                existing = next(r for r in self.registry.revisions() if r.sha256 == document.sha256)
                return Result(situation, existing, len(self.registry.chunks(existing.revision_id)), [])
            if situation == "correction" and not replace:
                raise NeedsConfirmation(
                    f"{identity.title} version {identity.version} already exists with different content.")

            revision = Revision(
                revision_id=f"{identity.doc_id}@{identity.version}#{document.sha256[:8]}",
                **identity.model_dump(), file_name=document.file_name, sha256=document.sha256,
                status="staging", uploaded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
            chunks = make_chunks(document.blocks, identity, revision.revision_id)
            if not chunks:
                raise DocumentError(f"{document.file_name}: no readable text was found.")

            # Until publish() succeeds, searches cannot see any of this.
            self.registry.stage(revision)
            self._cache_path(revision).parent.mkdir(parents=True, exist_ok=True)
            self._cache_path(revision).write_text(document.model_dump_json(indent=1), encoding="utf-8")
            self.vectors.add(chunks, self.vectors.embedder.embed_chunks([c.index_text for c in chunks]))
            replaced = self.registry.publish(revision.revision_id, chunks, extract_facts)

            self._refresh_keywords()
            self._delete_hidden()
            return Result(situation, revision.model_copy(update={"status": "ready"}), len(chunks), replaced)

    def remove(self, revision_id: str):
        with self._lock:
            self.registry.remove(revision_id, extract_facts)
            self._refresh_keywords()
            self._delete_hidden()

    def reindex(self) -> int:
        """Apply new chunk or model settings, using the cached parse results."""
        with self._lock:
            work = []
            for revision in self.registry.revisions():
                document = ParsedDocument.model_validate_json(
                    self._cache_path(revision).read_text(encoding="utf-8"))
                identity = Identity(**revision.model_dump(include=set(Identity.model_fields)))
                chunks = make_chunks(document.blocks, identity, revision.revision_id)
                work.append((revision, chunks, self.vectors.embedder.embed_chunks([c.index_text for c in chunks])))
            for revision, chunks, vectors in work:       # only once every embedding has succeeded
                self.vectors.add(chunks, vectors)
                self.registry.replace_chunks(revision.revision_id, chunks, extract_facts)
            self._refresh_keywords()
            self._delete_hidden()
            self.needs_reindex = self.missing_vectors()
            return len(work)

    # ---------- Upkeep ----------

    def missing_vectors(self) -> list[str]:
        """Ready revisions that vector search cannot fully see, e.g. after changing the model."""
        stored = self.vectors.chunk_ids()
        return sorted({c.revision_id for c in self.registry.chunks() if c.chunk_id not in stored})

    def _delete_hidden(self):
        """Delete everything stored for revisions that are removed, replaced or unfinished."""
        visible = {c.chunk_id for c in self.registry.chunks()}
        self.vectors.delete([c for c in self.vectors.chunk_ids() if c not in visible])
        for revision in self.registry.revisions("removed") + self.registry.revisions("staging"):
            self._cache_path(revision).unlink(missing_ok=True)
        self.registry.forget_hidden()

    def _refresh_keywords(self):
        self.keywords = KeywordIndex(self.registry.chunks())

    def _cache_path(self, revision: Revision) -> Path:
        return self.parsed_dir / f"{revision.doc_id}_v{revision.version}_{revision.sha256[:8]}.json"


__all__ = ["Describer", "DocumentError", "KnowledgeBase", "NeedsConfirmation", "Result", "describe_figures", "parse"]
