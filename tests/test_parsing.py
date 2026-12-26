import pymupdf
import pytest

from src import config
from src.chunker import count_tokens, make_chunks
from src.parser import DocumentError, parse, parse_date
from src.schemas import Block, Identity
from tests.conftest import draw_table, header, pdf, rate_card

WHO = Identity(doc_id="x", title="Services Guide", category="services", version="1", effective_date="2026-01-01")
LONG = "This is ordinary body text that explains the service in plain words."


def text_of(document):
    return "\n".join(b.text for b in document.blocks)


def test_pdf_keeps_page_section_and_table():
    data = pdf([
        [(80, 20, "Services Guide"), (120, 10, LONG), (150, 14, "Growth plan"), (180, 10, "Includes four articles a month.")],
        [(120, 10, "This continues on the next page of the document."), (260, 14, "Prices")],
    ], table_on=2)
    blocks = parse(data, "a.pdf").blocks
    assert [(b.kind, b.page, b.section) for b in blocks] == [
        ("text", 1, "Services Guide"), ("text", 1, "Growth plan"), ("text", 2, "Growth plan"), ("table", 2, "Prices")]
    assert blocks[-1].columns == ["Plan", "Monthly price"]
    assert blocks[-1].rows == [["Growth Retainer", "$3,500"], ["Scale Retainer", "$7,000"]]


def test_pdf_header_block_is_read_and_removed():
    lines = header(version="2", effective="1 December 2026").strip().splitlines()
    page = [(80, 20, "Rate Card")] + [(110 + 14 * i, 9, line) for i, line in enumerate(lines)] + [(220, 10, LONG)]
    document = parse(pdf([page]), "a.pdf")
    assert document.found == {"doc_id": "rate-card", "title": "Rate Card", "category": "pricing",
                              "version": "2", "effective_date": "2026-12-01"}
    assert text_of(document) == LONG


def test_repeated_headers_go_only_from_three_pages():
    def pages(count):
        return [[(30, 8, "Confidential"), (120, 10, f"{LONG} Part {'abc'[i]}."), (700, 10, "Terms apply."), (820, 8, f"Page {i + 1}")] for i in range(count)]
    three, two = text_of(parse(pdf(pages(3)), "a.pdf")), text_of(parse(pdf(pages(2)), "a.pdf"))
    assert "Confidential" not in three and "Page" not in three and three.count("Part") == 3
    assert three.count("Terms apply.") == 3              # repeated, but not in the margin
    assert "Confidential" in two


def test_one_page_document_loses_nothing():
    lines = ["First line of the page here.", "Second line of the page here.", "Third line of the page here."]
    text = text_of(parse(pdf([[(100 + 40 * i, 10, t) for i, t in enumerate(lines)]]), "a.pdf"))
    assert all(line in text for line in lines)


def test_table_continues_on_next_page():
    from tests.conftest import draw_table
    document = pymupdf.open()
    draw_table(document.new_page(), [["Plan", "Monthly price"], ["Starter", "$1,500"]], top=700)
    draw_table(document.new_page(), [["Growth", "$3,500"], ["Scale", "$7,000"]], top=60)
    blocks = parse(document.tobytes(), "a.pdf").blocks
    assert blocks[1].columns == ["Plan", "Monthly price"]
    assert blocks[1].rows == [["Growth", "$3,500"], ["Scale", "$7,000"]]


def test_blank_page_is_fine_and_a_file_of_only_photos_is_refused():
    document = pymupdf.open("pdf", pdf([[(100, 10, LONG)]]))
    document.new_page()
    assert parse(document.tobytes(), "a.pdf").blocks
    picture = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False)
    picture.clear_with(120)
    photos = pymupdf.open()
    photos.new_page().insert_image(pymupdf.Rect(0, 0, 400, 400), pixmap=picture)
    with pytest.raises(DocumentError, match="no readable text"):
        parse(photos.tobytes(), "a.pdf")


@pytest.mark.parametrize("data, name, message", [
    (b"not a pdf", "a.pdf", "damaged"), (b"x", "a.docx", "only PDF, TXT and MD"), (b"  \n", "a.txt", "no readable text")])
def test_bad_files_get_a_clear_message(data, name, message):
    with pytest.raises(DocumentError, match=message):
        parse(data, name)


def test_failed_table_detection_stops_the_upload(monkeypatch):
    monkeypatch.setattr(pymupdf.Page, "find_tables", lambda *_, **__: None)
    with pytest.raises(DocumentError, match="tables on page 1"):
        parse(pdf([[(100, 10, LONG)]]), "a.pdf")


def test_password_protected_pdf():
    document = pymupdf.open("pdf", pdf([[(100, 10, LONG)]]))
    data = document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="test", owner_pw="test")
    with pytest.raises(DocumentError, match="password"):
        parse(data, "a.pdf")


def test_headings_without_text_are_kept():
    page = [(80, 20, "Project Two"), (110, 8, "TIME LIMIT", "hebo"), (130, 14, "3 hours"), (160, 14, "Goal"), (190, 10, LONG)]
    blocks = parse(pdf([page]), "a.pdf").blocks
    assert [(b.section, b.text) for b in blocks] == [("Project Two", "Project Two\nTIME LIMIT\n3 hours"), ("Goal", LONG)]
    blocks = parse(b"# Guide\n\n## Goal\n\nSome text.\n\n## Contact us by email", "a.md").blocks
    assert [(b.section, b.text) for b in blocks] == [("Guide", "Guide"), ("Goal", "Some text."), ("Contact us by email",) * 2]


def test_markdown_table_and_section():
    block = parse(rate_card(), "a.md").blocks[0]
    assert (block.section, block.page, block.rows[1]) == ("Monthly plans", None, ["Growth Retainer", "$3,500", "$1,000", "6 months"])


def test_ambiguous_date_is_left_for_the_user():
    assert parse_date("01/12/2026") is None
    assert parse_date("December 1, 2026") == parse_date("2026-12-01") == parse_date("1 Dec 2026")


def test_stray_version_line_is_not_a_header_block():
    document = parse(b"Version: 2\n\nThe text of a normal note goes here.", "a.txt")
    assert document.found == {} and "Version: 2" in text_of(document)


def test_chunks_stay_inside_the_reranker_limit():
    blocks = [Block(kind="text", text=" ".join(f"Sentence number {i} explains one more detail." for i in range(200)), page=1, section="Very long section name " * 12),
              Block(kind="text", text="unbroken " * 900, page=2, section="B"),
              Block(kind="table", columns=["Plan", "Notes"], rows=[[f"Plan {i}", "word " * 60] for i in range(12)] + [["Huge", "word " * 700]], page=3, section="C")]
    chunks = make_chunks(blocks, WHO, "x@1#aaaa")
    assert max(count_tokens(c.text) for c in chunks) <= config.CHUNK_TOKENS
    assert 100 + max(count_tokens(c.index_text) for c in chunks) + 3 <= 512
    assert {c.page for c in chunks} == {1, 2, 3} and len({c.chunk_id for c in chunks}) == len(chunks)
    text = " ".join(c.text for c in chunks if c.page == 1)
    assert all(f"Sentence number {i} explains" in text for i in range(200))
    assert sum(c.text.count("unbroken") for c in chunks) == 900
    first, second = [c.text for c in chunks if c.page == 1][:2]
    repeated = second.split(". ")[0]
    assert repeated in first and first.count("Sentence") > 30   # starts by repeating whole sentences


def test_table_rows_become_readable_lines():
    chunk, = make_chunks(parse(rate_card(), "a.md").blocks, WHO, "x@1#aaaa")
    assert "Growth Retainer. Monthly price: $3,500. Setup fee: $1,000. Minimum term: 6 months." in chunk.text


def test_table_stays_under_its_heading_when_the_footer_is_written_first():
    """Many tools write the page footer before the body, which used to push tables to the top."""
    data = pdf([[(820, 8, "Training document Page 1"), (90, 18, "Rate Card"), (140, 10, "Prices are reviewed every year by the team."),
                 (270, 14, "2. Monthly plans"), (450, 14, "3. Terms"), (480, 10, "Payment is due within fifteen days.")]], table_on=1)
    blocks = parse(data, "x.pdf").blocks
    table = next(b for b in blocks if b.kind == "table")
    assert table.section == "2. Monthly plans"
    assert not any("Page 1" in b.text for b in blocks)


def test_text_that_overflows_its_table_cell_is_not_scrambled():
    document = pymupdf.open()
    page = document.new_page()
    rows = [["Risk", "Level"], ["Billing service may not support the peak load", "High"], ["Training is late", "Low, as the drafts are due in early September"]]
    draw_table(page, rows)
    table = next(b for b in parse(document.tobytes(), "x.pdf").blocks if b.kind == "table")
    assert [table.columns, *table.rows] == rows
