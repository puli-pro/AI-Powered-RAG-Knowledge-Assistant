"""Splits parsed blocks into chunks that never cross a page or section."""
import re
from functools import lru_cache
from itertools import groupby

from huggingface_hub import hf_hub_download
from huggingface_hub.errors import LocalEntryNotFoundError
from tokenizers import Tokenizer

from . import config
from .schemas import Block, Chunk, Identity


@lru_cache(maxsize=1)
def _tokenizer() -> Tokenizer:
    try:                                                 # after the first run, no network is needed
        path = hf_hub_download(config.RERANKER_MODEL, "tokenizer.json", local_files_only=True)
    except LocalEntryNotFoundError:
        path = hf_hub_download(config.RERANKER_MODEL, "tokenizer.json")
    tokenizer = Tokenizer.from_file(path)
    tokenizer.no_truncation()
    tokenizer.no_padding()
    return tokenizer


def count_tokens(text: str) -> int:
    """Counted with the reranker's own tokenizer, because its limit is the one that cuts text off."""
    return len(_tokenizer().encode(text, add_special_tokens=False).ids)


def make_chunks(blocks: list[Block], identity: Identity, revision_id: str) -> list[Chunk]:
    chunks = []

    def add(block: Block, text: str, rows=()):
        chunks.append(Chunk(
            chunk_id=f"{revision_id}#c{len(chunks) + 1:03}", revision_id=revision_id, page=block.page,
            section=block.section, content_type=block.kind, text=text, rows=list(rows), origin=block.origin,
            index_text=f"{_header(identity, block.section)}\n{text}"))

    for (_, _, kind, _), group in groupby(blocks, key=lambda b: (b.page, b.section, b.kind, b.origin)):
        group = list(group)
        if kind == "text":
            for text in _pack_paragraphs(["\n".join([b.text, *_link_lines(b)]) for b in group]):
                add(group[0], text)
        elif kind == "table":
            for block in group:
                for text, rows in _pack_table(block):
                    add(block, text, rows)
        else:
            for block in group:
                for text in _pack_paragraphs([_figure_text(block)]):
                    add(block, text)
    return chunks


def _header(identity: Identity, section: str | None) -> str:
    def build(title, name):
        tail = f" | Section: {name}" if name else ""
        return f"[{title} | v{identity.version} | effective {identity.effective_date}{tail}]"

    title, name = identity.title.split(), (section or "").split()
    while count_tokens(build(" ".join(title), " ".join(name))) > config.HEADER_TOKENS:
        longest = name if len(name) >= len(title) else title
        if len(longest) <= 1:
            longest[0] = longest[0][:len(longest[0]) // 2]
        else:
            longest.pop()
    return build(" ".join(title), " ".join(name))


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])(?<!\bRs\.)\s+(?=[A-Z0-9₹$€£\"'(])|\n", text)
    return [p for p in parts if p.strip()]


def _pack_paragraphs(paragraphs: list[str]) -> list[str]:
    """Fill chunks with whole paragraphs, splitting only those longer than a chunk into sentences.
    Each new chunk repeats the last sentence or so of the one before it."""
    pieces = []                                          # (text, what joins it to the previous piece)
    for paragraph in paragraphs:
        parts = [paragraph] if _fits(paragraph) else split_sentences(paragraph)
        parts = [cut for part in parts for cut in ([part] if _fits(part) else _cut_long(part))]
        pieces += [(part, "\n" if i == 0 else " ") for i, part in enumerate(parts)]

    packed, current = [], ""
    for piece, joiner in pieces:
        if not current:
            current = piece
        elif _fits(f"{current}{joiner}{piece}"):
            current += joiner + piece
        else:
            packed.append(current)
            repeated = f"{_tail(current)}{joiner}{piece}".strip()
            current = repeated if _fits(repeated) else piece
    return packed + [current] if current else packed


def _fits(text: str, limit: int | None = None) -> bool:
    return count_tokens(text) <= (limit or config.CHUNK_TOKENS)


def _tail(text: str) -> str:
    tail = ""
    for sentence in reversed(split_sentences(text)):
        longer = f"{sentence} {tail}".strip()
        if count_tokens(longer) > config.OVERLAP_TOKENS:
            break
        tail = longer
    return tail


def _cut_long(text: str, limit: int | None = None) -> list[str]:
    """Last resort for a sentence longer than a whole chunk: cut on token boundaries."""
    offsets = _tokenizer().encode(text, add_special_tokens=False).offsets
    # Cutting inside a word can add a token or two, so leave a little room.
    step = (limit or config.CHUNK_TOKENS) - 8
    starts = [offsets[i][0] for i in range(0, len(offsets), step)] + [len(text)]
    return [text[a:b].strip() for a, b in zip(starts, starts[1:]) if text[a:b].strip()]


def _row_sentence(columns: list[str], row: list[str]) -> str:
    """"Growth Retainer. Monthly price: $4,500." reads better to a search model than raw grid text."""
    parts = [row[0]] if row[0] else []
    parts += [f"{name}: {cell}" if name else cell for name, cell in zip(columns[1:], row[1:]) if cell]
    return ". ".join(p.rstrip(".") for p in parts) + "."


def _link_lines(block: Block) -> list[str]:
    return [f"Link: {link}" for link in block.links]


FIGURE_WORDS = {"figure": "Words in the figure: ", "described": "Description of the figure, written by AI: "}


def _figure_text(block: Block) -> str:
    words = block.text.replace("\n", ", ") if block.origin == "figure" else block.text
    body = FIGURE_WORDS.get(block.origin, "") + words if words else ""
    return "\n".join(part for part in [block.caption, body, *_link_lines(block)] if part)


def _pack_table(block: Block) -> list[tuple[str, list[dict]]]:
    """Every part of a table repeats its caption and notes, because a row like "West*" needs both."""
    after = "\n".join([*block.notes, *_link_lines(block)])
    spare = count_tokens(f"{block.caption}\n{after}")
    if spare <= config.ATTACHED_TOKENS:
        return [("\n".join(part for part in (block.caption, text, after) if part), rows)
                for text, rows in _pack_rows(block, config.CHUNK_TOKENS - spare)]
    return _pack_rows(block, config.CHUNK_TOKENS) + [
        (text, []) for text in _pack_paragraphs([part for part in (block.caption, after) if part])]


def _pack_rows(block: Block, limit: int) -> list[tuple[str, list[dict]]]:
    result, lines, rows = [], [], []

    def flush():
        if lines:
            result.append(("\n".join(lines), list(rows)))
            lines.clear()
            rows.clear()

    for row in block.rows:
        line = _row_sentence(block.columns, row)
        names = [name or f"column {i + 1}" for i, name in enumerate(block.columns)]
        record = {"": row[0], **dict(zip(names[1:], row[1:]))}      # "" holds the row label
        if not _fits("\n".join([*lines, line]), limit):
            flush()
        if not _fits(line, limit):
            result += [(part, [record] if i == 0 else []) for i, part in enumerate(_cut_long(line, limit))]
        else:
            lines.append(line)
            rows.append(record)
    flush()
    return result
