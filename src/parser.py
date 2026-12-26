"""Turns a PDF, TXT or MD file into clean blocks with page and section."""
import hashlib
import re
from collections import Counter
from datetime import date, datetime
from itertools import groupby
from pathlib import Path
from statistics import median

import ftfy
import pymupdf

from . import config, layout, scan
from .schemas import Block, ParsedDocument


class DocumentError(ValueError):
    """The file cannot be indexed. The message is written for the user."""


HEADER_LABELS = {
    "document id": "doc_id", "title": "title", "category": "category",
    "version": "version", "effective date": "effective_date",
}
HEADER_LINE = re.compile(r"^\W*(document id|title|category|version|effective date)\W*?:\W*(.*?)\W*$", re.I)
PAGE_NUMBER = re.compile(r"(?:^\W*|\bpage\s+)(\d+)(?:\s*(?:of|/)\s*\d+)?\W*$", re.I)
BULLET = re.compile(r"^\s*(?:[-*•‣▪◦–]|\d{1,2}[.)])\s+")


def parse(data: bytes, file_name: str, progress=None) -> ParsedDocument:
    """progress, if given, is called as progress(page, pages, scanned) before each page of a PDF is read."""
    suffix = Path(file_name).suffix.lower()
    if suffix not in config.ALLOWED_TYPES:
        raise DocumentError(f"{file_name}: only PDF, TXT and MD files are supported.")
    if len(data) > config.MAX_FILE_BYTES:
        raise DocumentError(f"{file_name}: the file is larger than {config.MAX_FILE_BYTES // 1024 ** 2} MB.")

    extra = {}
    if suffix == ".pdf":
        blocks, found, extra = _parse_pdf(data, file_name, progress or (lambda *_: None))
    else:
        blocks, found = _parse_text(data)
    if not any(b.text or b.rows or b.caption for b in blocks):
        raise DocumentError(f"{file_name}: no readable text was found.")
    return ParsedDocument(file_name=Path(file_name).name, sha256=hashlib.sha256(data).hexdigest(),
                          blocks=blocks, found=found, **extra)


def clean(text: str) -> str:
    return re.sub(r"[ \t\u00a0]+", " ", ftfy.fix_text(text)).strip()


class BlockList:
    """Collects blocks under their headings. A heading with nothing beneath it, such as
    "TIME LIMIT" followed by a large "3 hours", is kept as text so no words are lost."""

    def __init__(self, scanned=()):
        self.blocks, self.section, self.scanned = [], None, scanned
        self._empty: list[tuple[str, int | None]] = []   # headings still without content

    def heading(self, text: str, page: int | None = None, continues: bool = False):
        if continues and self._empty:
            text = f"{self._empty.pop()[0]} {text}"
        self.section = text
        self._empty.append((text, page))

    def add(self, kind: str, page: int | None = None, **content):
        if self._empty:
            self._keep(self._empty[:-1])                 # the last one is this block's own heading
            self._empty = []
        self.blocks.append(Block(kind=kind, page=page, section=self.section, **content))

    def finish(self) -> list[Block]:
        self._keep(self._empty)
        self._empty = []
        return self.blocks

    def _keep(self, headings):
        for page, group in groupby(headings, key=lambda h: h[1]):
            texts = [text for text, _ in group]
            origin = "scan" if page in self.scanned else ""
            self.blocks.append(Block(kind="text", page=page, section=texts[0], text="\n".join(texts), origin=origin))


# ---------- Header block ----------

def read_header_block(lines: list[str]) -> tuple[dict[str, str], set[int]]:
    """Find the identity lines near the top. Returns the values and the line positions used."""
    found, used = {}, set()
    for i, line in enumerate(lines[:25]):
        match = HEADER_LINE.match(line)
        if match and HEADER_LABELS[match[1].lower()] not in found and match[2]:
            found[HEADER_LABELS[match[1].lower()]] = match[2]
            used.add(i)
    if "doc_id" not in found and len(found) < 3:
        return {}, set()             # a stray "Version: 2" in the text is not a header block
    if "effective_date" in found:
        parsed = parse_date(found["effective_date"])
        if parsed:
            found["effective_date"] = parsed.isoformat()
        else:
            del found["effective_date"]
    return found, used


def parse_date(text: str) -> date | None:
    """Accept only unambiguous dates. 01/12/2026 could be two different days, so a person decides."""
    text = " ".join(text.replace(",", " ").split())
    for pattern in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    return None


# ---------- PDF ----------

def _parse_pdf(data: bytes, file_name: str, progress):
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception as error:
        raise DocumentError(f"{file_name}: the PDF is damaged and cannot be opened.") from error
    with pdf:
        if pdf.needs_pass:
            raise DocumentError(f"{file_name}: the PDF is password protected.")
        pages, scanned, unread, logos = [], [], [], _repeated_pictures(pdf)
        for number, page in enumerate(pdf, start=1):
            _set_upright(page)
            is_scan = _is_scan(page)
            if is_scan:
                scanned.append(number)
                if len(scanned) > config.MAX_SCANNED_PAGES:
                    raise DocumentError(f"{file_name}: more than {config.MAX_SCANNED_PAGES} scanned pages. "
                                        "Split the file and add the parts one by one.")
            progress(number, len(pdf), is_scan)
            try:
                pages.append(_read_scan(page) if is_scan else _read_page(page, logos))
            except scan.ReaderMissing as error:
                raise DocumentError(f"{file_name}: page {number} is a scan. {error}") from error
            if is_scan and not pages[-1]:                # a photo: keep it, it can still be described
                unread.append(number)
                scanned.remove(number)
                pages[-1].append(_figure(page, page.rect, ""))

    first_lines = [item["text"] for item in pages[0] if item["kind"] == "line"] if pages else []
    found, used = read_header_block(first_lines)       # before any cleaning removes lines
    if used:
        texts = {first_lines[i] for i in used}
        pages[0] = [i for i in pages[0] if i["kind"] != "line" or i["text"] not in texts]
    blocks, figures = _pdf_blocks(_drop_repeated_lines(pages, " ".join(first_lines[i] for i in used)), scanned)
    return blocks, found, {"scanned": scanned, "unread": unread, "figures": figures}


def _set_upright(page):
    """Turn the page so its text runs left to right, whichever way it was saved."""
    directions = Counter()
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            directions[tuple(round(v) for v in line["dir"])] += sum(len(s["text"]) for s in line["spans"])
    turn = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}.get(directions.most_common(1)[0][0]) if directions else page.rotation
    if turn is not None and turn != page.rotation:
        page.set_rotation(turn)
    if page.rotation:
        page.remove_rotation()                           # positions now match what a reader sees


def _is_scan(page) -> bool:
    """Is this page a picture of text? Blank pages and short text pages are not."""
    text = page.get_text().strip()
    pictures = [(pymupdf.Rect(i["bbox"]) & page.rect).get_area() / page.rect.get_area() for i in page.get_image_info()]
    if len(text) < config.MIN_PAGE_CHARS:
        return max(pictures, default=0) > 0.5 or not text and _has_marks(page)
    if text.count("\ufffd") > len(text) * 0.1:           # the file does not say which letters its shapes are
        return True
    # A scanner's own hidden text layer is often poor and never knows about tables.
    return max(pictures, default=0) > 0.85 and all(span["type"] == 3 for span in page.get_texttrace())


def _has_marks(page) -> bool:
    return bool(page.get_images() or page.get_drawings())


def _read_scan(page) -> list[dict]:
    """The same items as _read_page, from words recognised in the picture."""
    sheet = scan.read_page(page)
    segments, height, width = sheet.segments, sheet.rect.height, sheet.rect.width
    tables = _ruled_tables(sheet)
    free = [s for s in segments if not any(layout.inside(s["box"], t["box"]) for t in tables)]
    starts = layout.gutters(free, width)
    free = layout.split_lines(free, starts)
    tables += layout.open_tables(free, starts)
    free = [s for s in free if not any(layout.inside(s["box"], t["box"]) for t in tables)]

    items = []
    for number in range(-1, len(starts) + 1):            # -1: lines that run across the columns
        mine = [s for s in free if (-1 if layout.spans(s["box"], starts) else layout.column(s["box"], starts)) == number]
        for row in layout.in_rows(mine):
            box = pymupdf.Rect(row[0]["box"])
            for s in row[1:]:
                box |= s["box"]
            text = clean(" ".join(s["text"] for s in row))
            items.append({"kind": "line", "text": text, "size": max(s["size"] for s in row), "bold": all(s["bold"] for s in row),
                          "chars": len(text), "top": box.y0, "bottom": box.y1, "box": box,
                          "edge": box.y1 < height * 0.08 or box.y0 > height * 0.92})
    items = layout.reading_order(items + tables, starts)
    _number_paragraphs(items)
    items = _figures_above_captions(items, sheet)
    return layout.attach([i for i in items if i["kind"] != "line" or not _is_page_number(i, page.number + 1, items)])


def _ruled_tables(scanned) -> list[dict]:
    """Draw the ruled lines on an empty page, so the same table finder works for scans."""
    with pymupdf.open() as blank:
        sheet = blank.new_page(width=scanned.rect.width, height=scanned.rect.height)
        for x0, y0, x1, y1 in scanned.rules:                     # drawn a little long, so corners meet
            across = y0 == y1
            sheet.draw_line((x0 - 3 * across, y0 - 3 * (not across)), (x1 + 3 * across, y1 + 3 * (not across)))
        detected = sheet.find_tables(use_layout=False)
        tables = []
        for table in detected.tables if detected else []:
            def words_in(cell):
                mine = [s for s in scanned.segments if cell and layout.inside(s["box"], pymupdf.Rect(cell))]
                found = " ".join(clean(s["text"]) for row in layout.in_rows(mine) for s in row)
                return found or (scanned.look_again(pymupdf.Rect(cell)) if cell else "")

            rows = [[words_in(cell) for cell in row.cells] for row in table.rows]
            rows = [row for row in rows if any(row)]
            if len(rows) >= 2 and len(rows[0]) >= 2:
                tables.append({"kind": "table", "rows": rows, "box": pymupdf.Rect(table.bbox), "header": True})
    return tables


def _number_paragraphs(items: list[dict]):
    """A scan has no paragraph marks. A new one starts after a gap, a short last line, or a change of type."""
    steps = [b["top"] - a["top"] for a, b in zip(items, items[1:]) if a["kind"] == b["kind"] == "line" and b["top"] > a["top"]]
    usual, block, last = median(steps) if steps else 0, 0, None
    for item in items:
        if item["kind"] != "line":
            last = None
            continue
        if last:
            step, same_type = item["top"] - last["top"], abs(item["size"] - last["size"]) < 1.2 and item["bold"] == last["bold"]
            ended = last["text"][-1] in ".!?:" and last["box"].x1 < item["box"].x1 - 3 * item["size"]
            if not (0 < step < 1.3 * usual and same_type and not ended) or BULLET.match(item["text"]) \
                    or layout.CAPTION.match(item["text"]) or layout.NOTE.match(item["text"]):
                block += 1
        item["block"], last = block, item


def _figures_above_captions(items: list[dict], sheet) -> list[dict]:
    """On a scan, a figure is what stands between a "Figure 1" caption and the text above it:
    loose labels, or nothing readable at all."""
    n = 0
    while n < len(items):
        item = items[n]
        if item["kind"] == "line" and layout.is_caption(item["text"], "figure"):
            start = n
            while start and items[start - 1]["kind"] == "line" and items[start - 1]["box"].y1 <= item["box"].y0 + 2 \
                    and layout.words(items[start - 1]) <= layout.PROSE_WORDS and not items[start - 1]["bold"]:
                start -= 1
            above = items[start - 1] if start and items[start - 1]["box"].y1 < item["box"].y0 else None
            labels = items[start:n]
            top = above["box"].y1 if above else min([i["box"].y0 for i in labels] or [item["box"].y0]) - 20
            box = pymupdf.Rect(min(i["box"].x0 for i in [item, *labels]) - 10, top + 2, max(i["box"].x1 for i in [item, *labels]) + 10, item["box"].y0 - 2)
            if box.height > 50:
                box &= sheet.rect
                seen, closer = "\n".join(i["text"] for i in labels), sheet.words_in(box)
                items[start:n] = [{"kind": "figure", "box": box, "picture": sheet.picture(box),
                                   "text": max(closer, seen, key=lambda text: len(text.split()))}]
                n = start + 1
        n += 1
    return items


def _figure(page, box, text: str) -> dict:
    return {"kind": "figure", "box": box, "text": text, "picture": page.get_pixmap(clip=box, dpi=130, alpha=False).tobytes("png")}


def _repeated_pictures(pdf) -> set[bytes]:
    """Logos and decorations: the same picture on several pages."""
    if len(pdf) < 2:
        return set()
    seen = Counter(d for page in pdf for d in {i["digest"] for i in page.get_image_info(hashes=True)})
    return {digest for digest, count in seen.items() if count > 1}


def _read_figures(page, logos: set[bytes], tables: list[dict], lines: list[dict]) -> list[dict]:
    """Pictures, and drawings that have a figure caption. Page backgrounds, logos and icons are left out."""
    area = page.rect.get_area()
    boxes = [pymupdf.Rect(i["bbox"]) & page.rect for i in page.get_image_info(hashes=True) if i["digest"] not in logos]
    captions = [i["box"] for i in lines if layout.is_caption(i["text"], "figure")]
    if captions:
        boxes += [box for box in page.cluster_drawings() if any(
            min(abs(box.y1 - c.y0), abs(c.y1 - box.y0)) < 45 and box.x0 < c.x1 and box.x1 > c.x0 for c in captions)]
    joined = []
    for box in boxes:                                    # some tools cut one picture into strips
        touching = [other for other in joined if other.intersects(box + (-2, -2, 2, 2))]
        for other in touching:
            box = box | other
            joined.remove(other)
        joined.append(box)
    return [{"kind": "figure", "box": box} for box in joined
            if 0.02 * area < box.get_area() < 0.85 * area and box.height > 45 and box.width > 60
            and not any(box.intersects(t["box"]) for t in tables)]


def _read_page(page, logos=frozenset()) -> list[dict]:
    """Lines, tables and figures of one page, in reading order."""
    # Tables are found by their drawn lines. The optional layout model is switched off: it needs a
    # lot of memory, and when it fails PyMuPDF returns nothing, which would lose a table silently.
    detected = page.find_tables(use_layout=False)
    if detected is None:
        raise DocumentError(f"The tables on page {page.number + 1} could not be read. Nothing was indexed.")
    text_blocks = page.get_text("dict")["blocks"]
    spans = _pieces(page) if detected.tables else []
    tables = []
    for table in detected.tables:
        rows = [[clean((cell or "").replace("\n", " ")) for cell in row] for row in _table_cells(table, spans)]
        rows = [row for row in rows if any(row)]
        if len(rows) >= 2 and len(rows[0]) >= 2:
            tables.append({"kind": "table", "rows": rows, "box": pymupdf.Rect(table.bbox), "header": True})
    segments = [s for s in _segments(text_blocks) if not any(layout.inside(s["box"], t["box"]) for t in tables)]
    charts = layout.bar_charts(_filled_boxes(page), segments)
    named = [s for chart in charts for s in chart.pop("used")]
    segments = [s for s in segments if not any(s is other for other in named)]
    starts = layout.gutters(segments, page.rect.width)
    tables += layout.open_tables(segments, starts)

    items, height, marks = [], page.rect.height, _footnote_marks(text_blocks)
    for number, block in enumerate(text_blocks):
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            box = pymupdf.Rect(line["bbox"])
            middle = (box.tl + box.br) / 2
            if not spans or any(middle in t["box"] for t in tables):
                continue
            items.append({
                "kind": "line", "text": clean(_with_marks(line["spans"], marks)), "block": number,
                "size": max(s["size"] for s in spans), "bold": all(s["flags"] & 16 for s in spans),
                "chars": sum(len(s["text"]) for s in spans), "top": box.y0, "bottom": box.y1, "box": box,
                "edge": box.y1 < height * 0.08 or box.y0 > height * 0.92,
            })
    items = [i for i in _join_same_row(items, starts) if i["text"]]
    items = [i for i in items if not _is_page_number(i, page.number + 1, items) and not _only_holds(i, named)]
    figures = _read_figures(page, logos, tables, items)
    for figure in figures:
        within = [i for i in items if layout.inside(i["box"], figure["box"])]
        items = [i for i in items if not any(i is other for other in within)]
        figure |= _figure(page, figure["box"], "\n".join(i["text"] for i in within)
                          or ("" if any(figure["box"].intersects(c["box"]) for c in charts) else _words_in(page, figure["box"])))
    tables += charts
    _add_links(page, items, tables, figures)
    if starts and layout.jumbled(items, starts):
        items = layout.reading_order(items, starts)
    # Many tools write the footer before the body, so margin lines go where a reader sees them.
    items.sort(key=lambda i: 0 if not i["edge"] else -1 if i["top"] < height / 2 else 1)
    for thing in tables + figures:
        items.insert(_position(thing["box"], items), thing)
    return layout.attach(items)


def _filled_boxes(page) -> list[pymupdf.Rect]:
    """Every filled rectangle. One drawing can hold several, such as all the bars of a chart."""
    boxes = []
    for drawing in page.get_drawings():
        if drawing.get("fill") is not None:
            parts = [pymupdf.Rect(part[1]) for part in drawing["items"] if part[0] == "re"]
            boxes += parts or [pymupdf.Rect(drawing["rect"])]
    return boxes


def _only_holds(item: dict, segments: list[dict]) -> bool:
    """Is this line made of nothing but these segments? Then they are already kept elsewhere."""
    mine = sorted((s for s in segments if layout.inside(s["box"], item["box"])), key=lambda s: s["box"].x0)
    return bool(mine) and "".join("".join(s["text"] for s in mine).split()) == "".join(item["text"].split())


def _segments(text_blocks: list[dict]) -> list[dict]:
    """Runs of words with no wide gap inside."""
    found = []
    for line in (line for block in text_blocks for line in block.get("lines", [])):
        last = None
        for span in line["spans"]:
            if not span["text"].strip():
                continue
            # Heights follow the baseline: a cell with a "₹" from another font would look like another row.
            baseline = span["origin"][1]
            box = pymupdf.Rect(span["bbox"][0], baseline - 0.8 * span["size"], span["bbox"][2], baseline + 0.2 * span["size"])
            if last and box.x0 - last["box"].x1 < 0.9 * span["size"] and box.x0 > last["box"].x0:
                space = " " if box.x0 - last["box"].x1 > 0.15 * span["size"] else ""
                last["text"] += space + span["text"]
                last["box"] |= box
                last["bold"] = last["bold"] and bool(span["flags"] & 16)
            else:
                last = {"text": span["text"], "box": box, "size": span["size"], "bold": bool(span["flags"] & 16)}
                found.append(last)
    for s in found:
        s["text"] = clean(s["text"])
    return found


def _footnote_marks(text_blocks: list[dict]) -> set[str]:
    """The small raised marks that also begin a line, which makes them footnotes and not powers."""
    return {line["spans"][0]["text"].strip() for block in text_blocks for line in block.get("lines", [])
            if len(line["spans"]) > 1 and _raised(line["spans"][0], line["spans"][1])}


def _raised(span: dict, beside: dict) -> bool:
    return bool(span["flags"] & 1) or len(span["text"].strip()) <= 2 and span["size"] < 0.86 * beside["size"] \
        and span["bbox"][3] < beside["bbox"][3]


def _with_marks(spans: list[dict], marks: set[str]) -> str:
    """Keep raised characters apart, or "$42,000" with footnote 1 would read "$42,0001"."""
    text = ""
    for n, span in enumerate(spans):
        mark, raised = span["text"].strip(), len(spans) > 1 and _raised(span, spans[n - 1] if n else spans[1])
        if raised and mark in marks:
            text += f" [{mark}] " if text else f"[{mark}] "
        elif raised and mark.isdigit() and text[-1:].isalnum():
            text += f"^{span['text']}"
        else:
            text += span["text"]
    return text


def _words_in(page, box) -> str:
    try:
        return scan.read_picture(page, box)
    except scan.ReaderMissing:
        return ""                                        # the caption still makes the figure findable


def _add_links(page, items: list[dict], tables: list[dict], figures: list[dict]):
    """Web and email addresses behind the text. "See the training guide" is no answer without them."""
    found, words = [], None
    for link in page.get_links():
        url = link.get("uri", "")
        if not re.match(r"(?:https?://|mailto:)", url, re.I):
            continue                                     # a jump inside the document, or something unsafe
        words = words if words is not None else page.get_text("words")
        box = pymupdf.Rect(link["from"])
        name = clean(" ".join(w[4] for w in words if layout.inside(pymupdf.Rect(w[:4]), box)))
        if found and found[-1][0] == url and box.y0 - found[-1][2].y1 < 10:
            found[-1][1] = f"{found[-1][1]} {name}".strip()       # one link on two lines
        else:
            found.append([url, name, box])
    for url, name, box in found:
        address = re.sub(r"^mailto:", "", url, flags=re.I)
        middle = (box.tl + box.br) / 2
        owner = next((i for i in [*tables, *figures, *items] if middle in i["box"]), None)
        if owner and address.rstrip("/") not in name:
            owner.setdefault("links", []).append(f"{name} ({address})" if name else address)


def _is_page_number(item: dict, page_number: int, items: list[dict]) -> bool:
    match = PAGE_NUMBER.search(item["text"])
    if not match or int(match[1]) != page_number:
        return False
    # Some layouts have a deep bottom margin. There, only a number alone on the last line counts.
    return item["edge"] or bool(re.fullmatch(r"\W*\d+\W*", item["text"])) and item["top"] > 0.8 * max(
        i["box"].y1 for i in items) and all(i["box"].y0 <= item["box"].y0 + 2 for i in items)


def _position(box, items: list[dict]) -> int:
    """After the last thing above the table in the same column, otherwise before the first thing below it."""
    above = [n for n, i in enumerate(items) if i["box"].y1 <= box.y0 + 2 and i["box"].x0 < box.x1 and i["box"].x1 > box.x0]
    if above:
        return above[-1] + 1
    return next((n for n, i in enumerate(items) if i["box"].y0 >= box.y0), len(items))


def _pieces(page) -> list[dict]:
    """Text runs, split wherever the writing position jumps: that is where another cell begins."""
    pieces = []
    for block in page.get_text("rawdict")["blocks"]:
        for span in (s for line in block.get("lines", []) for s in line["spans"]):
            end = None
            for char in span["chars"]:
                box = pymupdf.Rect(char["bbox"])
                if end is None or box.x0 < end - 1 or box.x0 > end + span["size"]:
                    pieces.append({"text": "", "bbox": pymupdf.Rect(box)})
                pieces[-1]["text"] += char["c"]
                pieces[-1]["bbox"] |= box
                end = box.x1
    return [p for p in pieces if p["text"].strip()]


def _table_cells(table, spans: list[dict]) -> list[list[str | None]]:
    """PyMuPDF gathers a cell's characters by position. If text runs over into the next cell, the
    two are shuffled together, and past the last cell it is cut off. So for those rows each piece of text goes to the cell it starts in."""
    extracted = table.extract()
    if len(extracted) != len(table.rows):
        return extracted
    result, above = [], {}                               # above: the last cell of each column that has its own box
    for row, texts in zip(table.rows, extracted):
        boxes = [pymupdf.Rect(cell) if cell else None for cell in row.cells]
        owned = [[s for s in spans if box and box.x0 - 1 <= s["bbox"][0] < box.x1 - 1
                  and box.y0 <= (s["bbox"][1] + s["bbox"][3]) / 2 <= box.y1] for box in boxes]
        overflows = any(box and s["bbox"][2] > box.x1 and (after is None or any(_same_line(s, o) for o in after))
                        for box, mine, after in zip(boxes, owned, [*owned[1:], None]) for s in mine)
        cells = [" ".join(s["text"].strip() for s in mine) for mine in owned] if overflows else list(texts)
        own = [box for box in boxes if box]
        for n, box in enumerate(boxes):
            if box:
                above[n] = (box, cells[n], bool(result))
            elif n in above and above[n][2] and own and above[n][0].y1 > (own[0].y0 + own[0].y1) / 2:
                cells[n] = above[n][1]                   # a merged cell belongs to every row it spans
        result.append(cells)
    return result


def _same_line(a: dict, b: dict) -> bool:
    return min(a["bbox"][3], b["bbox"][3]) > max(a["bbox"][1], b["bbox"][1])


def _join_same_row(items: list[dict], starts: list[float]) -> list[dict]:
    """PyMuPDF can report one visual line as several pieces. Put them back together."""
    joined = []
    for item in items:
        last = joined[-1] if joined else None
        if last and last["block"] == item["block"] and abs(last["bottom"] - item["bottom"]) < 2 \
                and not any(last["box"].x1 <= x + 3 and item["box"].x0 >= x for x in starts):
            last["text"] = f"{last['text']} {item['text']}".strip()
            last["size"] = max(last["size"], item["size"])
            last["bold"] = last["bold"] and item["bold"]
            last["chars"] += item["chars"]
            last["links"] = last.get("links", []) + item.get("links", [])
            last["box"] |= item["box"]
        else:
            joined.append(item)
    return joined


def _drop_repeated_lines(pages: list[list[dict]], known: str = "") -> list[list[dict]]:
    """Removes headers and footers that repeat. The first copy stays, marked, if it says something
    found nowhere else, such as a phone number. known: words already kept as the document's identity."""
    if len(pages) < config.REPEAT_MIN_PAGES:
        return pages

    def key(item):
        return re.sub(r"\d+", "#", item["text"].lower())

    def outer(items):                # repeated lines in the body are content, so only margins count
        return [i for i in items if i["kind"] == "line" and i["edge"]]

    counts = Counter(k for items in pages for k in {key(i) for i in outer(items)})
    repeated = {k for k, n in counts.items() if n >= config.REPEAT_SHARE * len(pages)}
    margin = [i for items in pages for i in outer(items) if key(i) in repeated]
    drop = {id(i) for i in margin}

    def words(text):
        return set(re.findall(r"\w+", text.lower()))

    seen = words(known) | {"page", "of", str(len(pages))}
    for item in (i for items in pages for i in items if id(i) not in drop):
        seen |= words(" ".join(cell for row in item["rows"] for cell in row) if item["kind"] == "table" else item["text"])
    keep = set()
    for name in dict.fromkeys(key(i) for i in margin):
        copies = [i for i in margin if key(i) == name]
        always = set.intersection(*(words(i["text"]) for i in copies))       # a page counter changes, a fact does not
        fresh = always - seen
        if len(fresh) > 2 or any(re.search(r"\d", word) for word in fresh) or "@" in name and fresh:
            copies[0]["text"] = " ".join(w for w in copies[0]["text"].split() if words(w) <= always)
            copies[0]["margin"] = True
            keep.add(id(copies[0]))
            seen |= always
    return [[i for i in items if id(i) not in drop or id(i) in keep] for items in pages]


def _pdf_blocks(pages: list[list[dict]], scanned=()) -> tuple[list[Block], dict[int, bytes]]:
    margins = [(n, i["text"]) for n, items in enumerate(pages, start=1) for i in items if i.get("margin")]
    pages = [[i for i in items if not i.get("margin")] for items in pages]
    sizes = Counter()
    for items in pages:
        for item in items:
            if item["kind"] == "line":
                sizes[round(item["size"], 1)] += item["chars"]
    body_size = sizes.most_common(1)[0][0] if sizes else 0

    def is_heading(item):
        bullet = BULLET.match(item["text"])
        if item["edge"] or len(item["text"]) > 120 or bullet and not item["bold"] and not bullet[0].strip()[0].isdigit():
            return False
        if item["size"] >= body_size + 1:            # "2. Monthly plans" in larger type is a heading
            return True
        if bullet and not item["bold"]:
            return False
        return item["bold"] and len(item["text"]) <= 80 and item["text"][-1] not in ".,;:"

    result, pictures = BlockList(scanned), {}
    columns = None                                     # header of a table that may continue
    for number, items in enumerate(pages, start=1):
        paragraph, links, last = [], [], None
        origin = "scan" if number in scanned else ""

        def flush():
            if paragraph:
                result.add("text", number, text=_join_lines(paragraph), links=list(dict.fromkeys(links)), origin=origin)
                paragraph.clear()
                links.clear()

        for position, item in enumerate(items):
            about = {name: item[name] for name in ("caption", "notes", "links") if item.get(name)}
            if item["kind"] == "figure":
                flush()
                result.add("figure", number, text=item["text"], origin="figure" if item["text"] else origin, **about)
                pictures[id(result.blocks[-1])] = item["picture"]
                last = None
                continue
            if item["kind"] == "table":
                flush()
                rows = item["rows"]
                continued = position == 0 and columns and len(columns) == len(rows[0]) and rows[0] != columns \
                    and not item.get("caption")
                if not continued and not item["header"]:
                    columns = [""] * len(rows[0])
                elif not continued:
                    columns, rows = rows[0], rows[1:]
                elif rows[0] == columns:
                    rows = rows[1:]
                result.add("table", number, columns=columns, rows=rows, origin=origin, **about)
                last = None
                continue
            if not item["edge"]:
                columns = None                     # text after a table ends it
            if is_heading(item):
                flush()
                same = last and is_heading(last) and last["block"] == item["block"] \
                    and abs(last["size"] - item["size"]) < 0.5
                result.heading(item["text"], number, continues=bool(same))
            else:
                next_column = last and item["top"] < last["top"] and _cut_short(last["text"], item["text"])
                if last and last["block"] != item["block"] and not next_column:
                    flush()
                paragraph.append(item["text"])
                links += item.get("links", [])
            last = item
        flush()
    blocks = _finish_sentences(result.finish())
    blocks += [Block(kind="text", page=n, section="Header and footer", text=text, origin="scan" if n in scanned else "")
               for n, text in margins]
    return blocks, {n: pictures[id(b)] for n, b in enumerate(blocks) if id(b) in pictures}


def _cut_short(first: str, second: str) -> bool:
    return bool(re.search(r"[\w,;]-?$", first)) and second[0].islower()


def _finish_sentences(blocks: list[Block]) -> list[Block]:
    """A sentence cut in two by a page break is completed on the page where it begins. Otherwise
    neither half answers a question."""
    texts = {}
    for block in blocks:
        if block.kind == "text":
            texts.setdefault(block.page, []).append(block)
    for page, mine in texts.items():
        after = texts.get((page or 0) + 1)
        if not after or mine[-1].section != after[0].section or not _cut_short(mine[-1].text, after[0].text):
            continue
        rest = re.match(r".{1,400}?[.!?](?=\s|$)", after[0].text, re.S)
        if rest:
            mine[-1].text = _join_lines([mine[-1].text, rest[0]])
            after[0].text = after[0].text[rest.end():].strip()
    return [b for b in blocks if b.kind != "text" or b.text]


def _join_lines(lines: list[str]) -> str:
    text = ""
    for line in lines:
        if not text:
            text = line
        elif BULLET.match(line):
            text += "\n" + line
        elif re.search(r"[a-z]-$", text) and line[0].islower():
            text = text[:-1] + line                # auto- + mation
        else:
            text += " " + line
    return text


# ---------- TXT and MD ----------

def _parse_text(data: bytes):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    lines = text.splitlines()
    found, used = read_header_block(lines)
    lines = ["" if i in used else line for i, line in enumerate(lines)]

    result, paragraph, grid, fenced = BlockList(), [], [], False

    def flush():
        if paragraph:
            result.add("text", text=_join_lines(paragraph))
            paragraph.clear()
        if grid:
            rows = [[clean(cell) for cell in row.strip().strip("|").split("|")] for row in grid]
            rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            width = len(rows[0]) if rows else 0
            if len(rows) >= 2:
                body = [(r + [""] * width)[:width] for r in rows[1:]]
                result.add("table", columns=rows[0], rows=body)
            elif rows:
                result.add("text", text=" ".join(rows[0]))
            grid.clear()

    for line in lines:
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        heading = None if fenced else re.match(r"^#{1,6}\s+(.*?)\s*#*$", line)
        is_row = not fenced and line.strip().startswith("|")
        if heading:
            flush()
            if title := clean(heading[1].replace("*", "")):
                result.heading(title)
        elif not line.strip() or re.fullmatch(r"\s*([-*_])\s*(\1\s*){2,}", line):
            flush()
        elif is_row:
            if paragraph:
                flush()
            grid.append(line)
        else:
            if grid:
                flush()
            paragraph.append(clean(re.sub(r"\*\*|__", "", line)))
    flush()
    return result.finish(), found
