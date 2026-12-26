"""Data passed between the indexing steps."""
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# How the words were obtained, when they were not simply in the file: recognised on a scanned
# page, recognised inside a figure, or a description of a figure written by a model.
Origin = Literal["", "scan", "figure", "described"]


class Block(BaseModel):
    """One paragraph, table or figure, with where it came from."""
    kind: Literal["text", "table", "figure"]
    text: str = ""
    columns: list[str] = []          # tables only
    rows: list[list[str]] = []       # tables only
    page: int | None = None          # None for TXT and MD
    section: str | None = None
    caption: str = ""                # tables and figures
    notes: list[str] = []            # tables only: footnotes, sources
    links: list[str] = []            # "training guide (https://...)"
    origin: Origin = ""


class Identity(BaseModel):
    """What a person confirms before a document is indexed."""
    doc_id: str
    title: str
    category: str
    version: str
    effective_date: date

    @field_validator("doc_id", "category")
    @classmethod
    def _slug(cls, value: str) -> str:
        value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
        if not value:
            raise ValueError("must contain letters or numbers")
        return value

    @field_validator("title")
    @classmethod
    def _title(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("version", mode="before")
    @classmethod
    def _version(cls, value) -> str:
        match = re.fullmatch(r"v?(\d+(?:\.\d+)*)", str(value).strip().lower())
        if not match:
            raise ValueError("must be a number such as 2 or 2.1")
        return re.sub(r"(\.0+)+$", "", match[1])


class ParsedDocument(BaseModel):
    file_name: str
    sha256: str
    blocks: list[Block]
    found: dict[str, str] = {}       # header block values, possibly incomplete
    scanned: list[int] = []          # pages whose text was recognised from a picture
    unread: list[int] = []           # pages that are pictures without any readable words
    # Pictures of the figures as PNG, by block position. Only needed to describe them, so never stored.
    figures: dict[int, bytes] = Field(default={}, exclude=True)


class Chunk(BaseModel):
    chunk_id: str
    revision_id: str
    page: int | None
    section: str | None
    content_type: Literal["text", "table", "figure"]
    text: str                        # shown to people and checked for quotes
    index_text: str                  # header + text, used for search
    rows: list[dict[str, str]] = []  # tables only: column name -> cell
    origin: Origin = ""


class Fact(BaseModel):
    revision_id: str
    chunk_id: str
    entity: str                      # comparison key, e.g. "growth"
    label: str                       # as written, e.g. "Growth Retainer"
    field: str
    value: float
    unit: str
    raw_text: str


class Revision(BaseModel):
    revision_id: str
    doc_id: str
    title: str
    file_name: str
    category: str
    version: str
    effective_date: date
    sha256: str
    status: Literal["staging", "ready", "removed"]
    uploaded_at: str

    @property
    def order(self):
        return self.effective_date, tuple(int(n) for n in self.version.split("."))
