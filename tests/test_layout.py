"""Pages people really send: columns, unruled tables, captions, notes, links, pictures and scans.
The files in tests/files were made with a browser and with LaTeX, then one was printed to a tilted, noisy scan."""
import sqlite3
from pathlib import Path

import pymupdf
import pytest

from src import config
from src.chunker import count_tokens, make_chunks
from src.parser import parse
from src.registry import Registry
from src.schemas import Block, Identity, ParsedDocument
from src.vision import describe_figures
from tests.conftest import pdf

FILES = Path(__file__).parent / "files"
WHO = Identity(doc_id="x", title="Harbour", category="reports", version="1", effective_date="2026-01-01")
SECTIONS = ["Harbour Migration Report", "1. Overview", "2. Regions", "3. Training", "4. Budget", "5. Support load", "6. Risks"]
BUDGET = [["Licences", "$42,000", "$39,500"], ["Contractors", "$88,000", "$61,200"], ["Training", "$15,000", "$4,750"]]
REGIONS = [["North", "1,200", "14 March"], ["South", "8,450", "18 April"], ["West", "5,300", "16 May*"]]


def read(name):
    return parse((FILES / name).read_bytes(), name)


def of(document, kind):
    return [b for b in document.blocks if b.kind == kind]


def page_of(words, **options) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    for x, y, text in words:
        page.insert_text((x, y), text, fontsize=options.get("size", 10))
    return document.tobytes()


def check_harbour(document):
    assert list(dict.fromkeys(b.section for b in document.blocks)) == SECTIONS     # left column, then right
    regions, budget = of(document, "table")
    assert (regions.columns, regions.rows) == (["Region", "Customers", "Move date"], REGIONS)
    assert (budget.columns, budget.rows) == (["Item", "Planned", "Spent"], BUDGET)          # this one has no grid
    assert regions.caption == "Table 1: Regions and their move dates."
    assert regions.notes == ["* The West date depends on the new data centre being ready."]
    assert budget.notes == ["Note: figures exclude tax and were taken on 28 February."]
    figure, = of(document, "figure")
    assert figure.caption.startswith("Figure 1: Support tickets fell to 60 in April") and figure.origin == "figure"
    assert {"Monthly", "140", "120", "95", "60", "Jan", "Apr"} <= set(figure.text.split())
    assert any("tries again two weeks later." in b.text for b in of(document, "text"))


def test_two_columns_digital():
    document = read("two_columns.pdf")
    check_harbour(document)
    assert document.scanned == [] and {b.origin for b in of(document, "text")} == {""}
    links = [link for b in document.blocks for link in b.links]
    assert links[0] == "training guide (https://example.com/harbour/training)" and "(harbour@example.com)" in links[1]


def test_two_columns_scanned():
    seen = []
    document = parse((FILES / "two_columns_scanned.pdf").read_bytes(), "scan.pdf", lambda *step: seen.append(step))
    check_harbour(document)
    assert document.scanned == [1] and seen == [(1, 1, True)]
    assert {b.origin for b in document.blocks if b.kind != "figure"} == {"scan"}


def test_sideways_scan_is_turned():
    source = pymupdf.open(FILES / "two_columns_scanned.pdf")
    turned = pymupdf.open()
    page = turned.new_page(width=source[0].rect.height, height=source[0].rect.width)
    page.show_pdf_page(page.rect, source, 0, rotate=90)
    check_harbour(parse(turned.tobytes(), "side.pdf"))


def test_latex_columns_footnotes_and_a_table_across_the_page():
    document = read("two_columns_latex.pdf")
    regions, budget = of(document, "table")
    assert regions.rows[0] == ["North", "1,200", "14 March"] and regions.caption.startswith("Table 1")
    assert budget.columns == ["Item", "Planned", "Spent", "Owner"] and budget.page == 2
    text = "\n".join(b.text for b in document.blocks)
    assert "two weeks later. [1]" in text and "[1] The old system stays available" in text
    # A sentence that runs from page 1, past a table, onto page 2 is kept whole on page 1.
    assert any(b.page == 1 and "stop invoices from reaching customers after the move." in b.text for b in document.blocks)
    assert not any(b.text.strip() in ("1", "2") for b in document.blocks)          # page numbers


def test_three_columns_with_a_wrapped_table_below():
    table, = of(read("three_columns.pdf"), "table")
    assert table.columns == ["Service", "What the customer gets", "Price"]
    assert table.rows[1] == ["Express", "Next day before noon, with a photograph as proof of delivery and a call from the driver", "₹340"]
    assert table.rows[2][1:] == ["Between eight and eleven in the evening", "₹510"]


def test_columns_stored_line_by_line_are_read_down():
    lines = [(x, 100 + 14 * n, f"{side} line {n} tells one part of the story")
             for n in range(10) for x, side in ((50, "Left"), (310, "Right"))]
    text = parse(page_of(lines), "a.pdf").blocks[0].text
    assert text.index("Left line 9") < text.index("Right line 0")


@pytest.mark.parametrize("words", [
    [(x, 100 + 14 * n, t) for n in range(5) for x, t in ((60, f"{n + 1}."), (90, f"Step {n} must be done before noon"))],
    [(60, 100, "Data Analyst, Northwind"), (400, 100, "2023 to 2025"), (60, 120, "Built the weekly sales reports used by four regional teams.")],
])
def test_lists_and_headed_lines_are_not_tables(words):
    assert not of(parse(page_of(words), "a.pdf"), "table")


def test_boxes_side_by_side_are_not_a_table():
    boxes = [("Read", "Sales intent, plus any", "fields in this message,", "each with its words"),
             ("Merge", "Check email and", "budget. New values", "replace old ones"),
             ("Score", "Apply the rubric and", "store each part of", "the score")]
    words = [(60 + 170 * c, 100 + 13 * n, t) for c, box in enumerate(boxes) for n, t in enumerate(box)]
    assert not of(parse(page_of(words), "a.pdf"), "table")


def test_short_rows_with_values_are_kept_apart():
    rows = [("Item", "Unit", "Price"), ("Growth plan", "per month", "$3,500"), ("extra hours", "per hour", "$80"), ("Setup", "once", "$500")]
    table, = of(parse(page_of([(60 + 150 * c, 100 + 13 * n, t) for n, row in enumerate(rows) for c, t in enumerate(row)]), "a.pdf"), "table")
    assert table.rows == [list(row) for row in rows[1:]]


def test_labels_without_a_header_row_lose_nothing():
    rows = [("Languages", "Python, SQL"), ("Tools", "Excel, Tableau"), ("Cloud", "AWS"), ("Editor", "Vim")]
    document = parse(page_of([(x, 100 + 16 * n, t) for n, row in enumerate(rows) for x, t in zip((60, 200), row)]), "a.pdf")
    chunk, = make_chunks(document.blocks, WHO, "x@1#aaaa")
    assert "Languages. Python, SQL." in chunk.text and "Editor. Vim." in chunk.text


def test_powers_and_footnotes_do_not_join_numbers():
    document = pymupdf.open()
    page = document.new_page()
    page.insert_htmlbox((60, 60, 500, 300), "<p>The fee is $4,500<sup>1</sup> for each office of the company.</p>"
                        "<p>A room of 40 m<sup>2</sup> is the smallest we rent out to anyone.</p><p><sup>1</sup> Before tax is added to it.</p>")
    text = "\n".join(b.text for b in parse(document.tobytes(), "a.pdf").blocks)
    assert "$4,500 [1] for" in text and "[1] Before tax" in text and "m^2" in text


def test_rotated_page_reads_the_same():
    document = pymupdf.open(FILES / "two_columns.pdf")
    document[0].set_rotation(90)
    check_harbour(parse(document.tobytes(), "a.pdf"))


def test_captions_notes_and_links_travel_with_every_part_of_a_table():
    block = Block(kind="table", columns=["Plan", "Notes"], rows=[[f"Plan {n}", "word " * 60] for n in range(12)], page=1,
                  caption="Table 4: Plans.", notes=["* Subject to change."], links=["terms (https://example.com/t)"])
    chunks = make_chunks([block], WHO, "x@1#aaaa")
    assert len(chunks) > 1 and max(count_tokens(c.text) for c in chunks) <= config.CHUNK_TOKENS
    assert all(c.text.startswith("Table 4: Plans.\n") and c.text.endswith("* Subject to change.\nLink: terms (https://example.com/t)") for c in chunks)


def test_photo_page_does_not_block_the_document():
    document = pymupdf.open("pdf", pdf([[(100, 10, "This is ordinary body text that explains the service.")]]))
    picture = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False)
    picture.clear_with(120)
    document.new_page().insert_image(pymupdf.Rect(0, 0, 595, 842), pixmap=picture)
    parsed = parse(document.tobytes(), "a.pdf")
    assert parsed.unread == [2] and parsed.scanned == [] and len(parsed.figures) == 1
    assert [c.page for c in make_chunks(parsed.blocks, WHO, "x@1#aaaa")] == [1]


def test_descriptions_are_marked_and_kept_apart():
    document = read("two_columns.pdf")
    asked = []

    def describe(figures):
        asked.extend(figures)
        return {0: "Tickets were 120 in January and 60 in April."}

    described = describe_figures(document, describe)
    assert asked[0][0].startswith("Figure 1") and asked[0][1].startswith(b"\x89PNG")
    chunk = next(c for c in make_chunks(described.blocks, WHO, "x@1#aaaa") if c.origin == "described")
    assert "written by AI: Tickets were 120" in chunk.text and chunk.page == 1
    again = ParsedDocument.model_validate_json(described.model_dump_json())        # survives a reindex, without the pictures
    assert again.blocks == described.blocks and "figures" not in described.model_dump()


def test_an_index_from_before_scans_still_opens(tmp_path):
    path = tmp_path / "registry.sqlite3"
    db = sqlite3.connect(path)
    db.executescript("CREATE TABLE chunks (chunk_id TEXT PRIMARY KEY, revision_id TEXT, position INTEGER, page INTEGER, "
                     "section TEXT, content_type TEXT, text TEXT, index_text TEXT, rows TEXT);"
                     "INSERT INTO chunks VALUES ('a#c001', 'a', 0, 1, NULL, 'text', 'Hello', 'Hello', '[]');"
                     "CREATE TABLE revisions (revision_id TEXT PRIMARY KEY, doc_id TEXT, title TEXT, file_name TEXT, category TEXT, "
                     "version TEXT, effective_date TEXT, sha256 TEXT, status TEXT, uploaded_at TEXT);"
                     "INSERT INTO revisions VALUES ('a', 'a', 'A', 'a.txt', 'x', '1', '2026-01-01', 'f', 'ready', '')")
    db.commit()
    db.close()
    Registry(path)
    assert Registry(path).chunks()[0].origin == ""
