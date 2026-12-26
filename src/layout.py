"""Works out how a page is arranged from where its words are: columns, reading order, and tables
drawn without lines. It sees only boxes and text, so digital and scanned pages share the same rules.

A segment is a run of words with no wide gap in it: {"text", "box", "size", "bold"}.
"""
import re
from statistics import median

import pymupdf

PROSE_WORDS = 4                  # a run this long is a sentence, not a table cell or a label
CELL_WORDS = 5                   # two columns with cells usually this long are text side by side
NUMBER = re.compile(r"\d")
CHART_VALUE = "Value in the chart"     # our own words, the column name of a bar chart
MARKER = re.compile(r"^(?:[-*•‣▪◦–]|\(?\w{1,3}[.)])$")          # "1." or a bullet
CAPTION = re.compile(r"^(?P<kind>table|tab|figure|fig|chart|exhibit|image)\b\.?\s*(?:\d+|[A-Z]\b|[IVX]+\b)"
                     r"(?:[.\-]\d+)*\s*(?P<mark>[:.\-–—|])?\s*(?P<rest>.*)", re.I | re.S)
NOTE = re.compile(r"^(?:[*†‡§]|\[\w\]|\(?[a-e]\)\s|(?:foot)?notes?\s*[:.]|n\.?b\.?[:.]|sources?\s*:)", re.I)


def words(segment: dict) -> int:
    return len(segment["text"].split())


# ---------- Columns ----------

def gutters(segments: list[dict], width: float) -> list[float]:
    """Where each further text column starts. A page has columns only if whole lines of text
    stand side by side, so tables and forms on a one-column page do not count."""
    lines = [s for s in segments if words(s) >= PROSE_WORDS and s["box"].x1 - s["box"].x0 > width * 0.12]
    starts = []
    for left in lines:
        beside = [r["box"].x0 for r in lines
                  if r["box"].x0 > left["box"].x1 and abs(middle(r) - middle(left)) < left["size"]]
        if beside:
            starts.append(min(beside))
    found = []
    for start in sorted(starts):
        if found and start - found[-1][-1] < width * 0.03:
            found[-1].append(start)
        else:
            found.append([start])
    return [median(group) - 3 for group in found if len(group) >= 4]


def middle(segment: dict) -> float:
    return (segment["box"].y0 + segment["box"].y1) / 2


def spans(box, starts: list[float]) -> bool:
    return any(box.x0 < x - 6 and box.x1 > x + 9 for x in starts)


def column(box, starts: list[float]) -> int:
    return sum((box.x0 + box.x1) / 2 > x for x in starts)


def reading_order(items: list[dict], starts: list[float]) -> list[dict]:
    """Down each column in turn. Something across the whole page ends the columns above it."""
    across = sorted((i for i in items if spans(i["box"], starts)), key=lambda i: i["box"].y0)
    place = {id(i): n for n, i in enumerate(across)}

    def key(item):
        box = item["box"]
        if id(item) in place:
            return place[id(item)], 0, 0, box.y0, box.x0
        above = sum(middle(a) < middle(item) for a in across)
        return above - 1, 1, column(box, starts), box.y0, box.x0

    return sorted(items, key=key)


def jumbled(items: list[dict], starts: list[float]) -> bool:
    """Does the file list its lines in an order that hops between the columns?"""
    def hops(order):
        sides = [column(i["box"], starts) for i in order if not spans(i["box"], starts)]
        return sum(a != b for a, b in zip(sides, sides[1:]))
    return hops(items) > 2 * hops(reading_order(items, starts)) + 2


# ---------- Bar charts ----------

def bar_charts(boxes: list, segments: list[dict]) -> list[dict]:
    """Joins the name under each bar to the number printed on it: "Q3" and "83%" mean nothing apart.
    A chart counts only if every bar has one name and one number of its own. If not, its words stay as they were."""
    charts = []
    for upright in (True, False):
        def turned(box):             # a sideways chart is an upright one with x and y exchanged
            return pymupdf.Rect(box) if upright else pymupdf.Rect(-box.y1, -box.x1, -box.y0, -box.x0)

        rows = []                    # bars that stand on one line and are equally wide
        for box in sorted((turned(b) for b in boxes if b.width > 2 and b.height > 2), key=lambda b: b.x0):
            for row in rows:
                if abs(row[0].y1 - box.y1) < 1.5 and abs(row[0].width - box.width) < 0.1 * box.width and box.x0 >= row[-1].x1 - 0.5:
                    row.append(box)
                    break
            else:
                rows.append([box])
        nearby = [(turned(s["box"]), s) for s in segments]
        for bars in rows:
            if len(bars) < 3 or max(b.height for b in bars) - min(b.height for b in bars) < 3:
                continue
            found = [_bar(bar, nearby, upright) for bar in bars]
            used = [s for pair in found if pair for s in pair]
            if all(found) and len({id(s) for s in used}) == 2 * len(bars):
                box = pymupdf.Rect(used[0]["box"])
                for other in [s["box"] for s in used] + [turned(b) for b in bars]:
                    box |= other
                order = found if upright else found[::-1]              # top to bottom
                charts.append({"kind": "table", "header": True, "box": box, "used": used,
                               "rows": [["", CHART_VALUE], *([name["text"], value["text"]] for name, value in order)]})
    return charts


def _bar(bar, nearby: list[tuple], upright: bool):
    """The name just below a bar and the number at its top, or None."""
    names, values = [], []
    for box, segment in nearby:
        across = (box.x0 + box.x1) / 2
        if not bar.x0 - 0.3 * bar.width <= across <= bar.x1 + 0.3 * bar.width:
            continue
        size, up = segment["size"], (box.y0 + box.y1) / 2
        if -2 <= box.y0 - bar.y1 <= (2 * size + 4 if upright else 150):      # names beside sideways bars start in one column
            names.append((box.y0, segment))
        elif NUMBER.search(segment["text"]) and words(segment) <= 2 and bar.y0 - 2 * size - (0 if upright else 40) <= up <= bar.y1:
            values.append((abs(up - bar.y0), segment))
    if not names or not values:
        return None
    return min(names, key=lambda n: n[0])[1], min(values, key=lambda v: v[0])[1]


# ---------- Tables without lines ----------

def open_tables(segments: list[dict], starts: list[float]) -> list[dict]:
    """Tables recognised by cells that line up in at least three rows."""
    tables, free = [], segments
    if starts:                   # first the ones that run across the whole page
        for table in _find(free, 3):
            if spans(table["box"], starts) and not _beside_text(table, starts):
                tables.append(table)
        free = [s for s in free if not any(inside(s["box"], t["box"]) for t in tables)]
    for number in range(len(starts) + 1):
        mine = [s for s in free if column(s["box"], starts) == number and not spans(s["box"], starts)]
        tables += _find(mine, 2)
    return tables


def inside(box, outer) -> bool:
    return outer.contains(pymupdf.Point((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2))


def _beside_text(table: dict, starts: list[float]) -> bool:
    """A table in one column next to anything else in the other is not one wide table."""
    cells = [s for row in table["cells"] for cell in row for s in cell]
    edges = [min(s["box"].x0 for s in cells), *(x + 3 for x in starts)]
    width = edges[1] - edges[0]
    return any(CAPTION.match(s["text"]) or words(s) > PROSE_WORDS and not spans(s["box"], starts)
               and s["box"].x1 - s["box"].x0 > width * 0.7 and any(abs(s["box"].x0 - x) < 4 for x in edges) for s in cells)


def split_lines(segments: list[dict], starts: list[float]) -> list[dict]:
    """The scan reader sometimes reads straight across two columns. Cut those lines where the next column begins."""
    first = [s["box"].x0 for s in segments if words(s) >= PROSE_WORDS and column(s["box"], starts) == 0]
    edges, result = [median(first) if first else 0, *(x + 3 for x in starts)], []
    for s in segments:
        run = s.get("words", [])
        if not any(-8 < s["box"].x0 - edge < 25 for edge in edges):
            run = []             # it does not begin where a column does, so it is a centred title
        cuts = [n for n in range(1, len(run)) if any(abs(run[n][1].x0 - 3 - x) < 5 and run[n - 1][1].x1 <= x + 5 for x in starts)]
        for a, b in zip([0, *cuts], [*cuts, len(run)]) if cuts else []:
            box = pymupdf.Rect(run[a][1])
            for _, word in run[a + 1:b]:
                box |= word
            result.append({**s, "text": " ".join(text for text, _ in run[a:b]), "box": box, "words": run[a:b]})
        if not cuts:
            result.append(s)
    return result


def in_rows(segments: list[dict]) -> list[list[dict]]:
    rows = []
    for s in sorted(segments, key=middle):
        if rows and any(abs(middle(o) - middle(s)) < 0.35 * max(o["size"], s["size"]) for o in rows[-1]):
            rows[-1].append(s)
        else:
            rows.append([s])
    return [sorted(row, key=lambda s: s["box"].x0) for row in rows]


def _find(segments: list[dict], fewest_columns: int) -> list[dict]:
    rows, found, n = in_rows(segments), [], 0
    while n < len(rows):
        midway = n and len(rows[n]) == len(rows[n - 1]) and _continues([[s] for s in rows[n - 1]], [[s] for s in rows[n]])
        end = _run(rows, n) if len(rows[n]) > 1 and not midway else n
        table = _table(rows[n:end], fewest_columns) if end - n >= 3 else None
        if table:
            found.append(table)
        n = end if table else n + 1
    return found


def _run(rows: list[list[dict]], start: int) -> int:
    """The row after the last one that can belong to a table starting here."""
    end, height = start + 1, median(s["size"] for s in rows[start])
    for n in range(start + 1, len(rows)):
        row, bottom = rows[n], max(s["box"].y1 for s in rows[n - 1])
        gap = min(s["box"].y0 for s in row) - bottom
        if gap > 2.2 * height or not 0.75 < median(s["size"] for s in row) / height < 1.35:
            break
        if len(row) > 1:
            end = n + 1
        elif gap > 0.7 * height or words(row[0]) > 8 and row[0]["box"].x0 < rows[start][1]["box"].x0 - 4 or CAPTION.match(row[0]["text"]) or NOTE.match(row[0]["text"]):
            break                # one cell on its own must be the rest of the row above it
        elif gap < 0.35 * height and row[0]["box"].x0 > rows[start][0]["box"].x1:
            end = n + 1
    return end


def _table(rows: list[list[dict]], fewest_columns: int) -> dict | None:
    ranges = []                  # columns are the stretches of page width that cells occupy
    for box in sorted((s["box"] for row in rows if len(row) > 1 for s in row), key=lambda b: b.x0):
        if ranges and box.x0 < ranges[-1][1]:
            ranges[-1][1] = max(ranges[-1][1], box.x1)
        else:
            ranges.append([box.x0, box.x1])
    if len(ranges) < fewest_columns:
        return None

    grid = []
    for row in rows:
        cells = [[] for _ in ranges]
        for s in row:
            cells[max(range(len(ranges)), key=lambda c: min(s["box"].x1, ranges[c][1]) - max(s["box"].x0, ranges[c][0]))].append(s)
        gap = min(s["box"].y0 for s in row) - max((s["box"].y1 for cell in grid[-1] for s in cell), default=0) if grid else 0
        if grid and gap < 0.5 * row[0]["size"] and (not cells[0] or _continues(grid[-1], cells)):
            for old, more in zip(grid[-1], cells):       # the rest of a cell that wrapped
                old += more
        else:
            grid.append(cells)
    filled = [[bool(cell) for cell in row] for row in grid]
    if len(grid) < 3 or sum(map(sum, filled)) < 0.7 * len(grid) * len(ranges):
        return None

    texts = [[" ".join(s["text"] for s in cell).strip() for cell in row] for row in grid]
    body = list(zip(*texts[1:]))
    lengths = [median(len(s["text"].split()) for row in grid for s in row[c]) for c in range(len(ranges))]
    if sum(length >= CELL_WORDS for length in lengths) >= 2:
        return None              # two columns of sentences
    if len(ranges) == 2 and all(MARKER.match(t) for t in (row[0] for row in texts) if t):
        return None              # a list with its numbers set apart

    first = [s for cell in grid[0] for s in cell]
    rest = [s for row in grid[1:] for cell in row for s in cell]
    bold = all(s["bold"] for s in first) and not all(s["bold"] for s in rest)
    figures = [bool(head) and not NUMBER.search(head) and sum(bool(NUMBER.search(t)) for t in cells) >= 0.6 * len(cells)
               for head, cells in zip(texts[0], body)]
    header = bold or any(figures) or len(ranges) > 2 and all(texts[0]) and not any(map(NUMBER.search, texts[0]))
    if len(ranges) == 2 and not header and lengths[1] >= CELL_WORDS:
        return None
    box = pymupdf.Rect(first[0]["box"])
    for s in first + rest:
        box |= s["box"]
    return {"kind": "table", "rows": texts, "box": box, "header": header, "cells": grid}


def _continues(above: list[list[dict]], row: list[list[dict]]) -> bool:
    """Whether a row only carries on the sentences above it. Boxes side by side on a slide look like this."""
    carried = []
    for old, new in zip(above, row):
        before, after = (" ".join(s["text"] for s in cell).strip() for cell in (old, new))
        if NUMBER.search(before) and NUMBER.search(after):
            return False         # values under values are a new row
        carried.append(before[:1].isupper() and after[:1].islower() and before[-1] not in ".!?")
    return sum(carried) >= 2 or carried[0] and not any(new and not c for new, c in zip(row, carried))


# ---------- Captions and notes ----------

def is_caption(text: str, about: str) -> bool:
    match = CAPTION.match(text)
    if not match or len(text.split()) > 60:
        return False
    if (match["kind"].lower() in ("table", "tab")) != (about == "table"):
        return False
    # "Table 2 shows that..." is a sentence about the table, not its caption.
    return bool(match["mark"]) or not match["rest"] or match["rest"][0].isupper()


def attach(items: list[dict]) -> list[dict]:
    """Move captions and notes out of the text and onto the table or figure they belong to."""
    groups = []
    for item in items:
        if item["kind"] == "line" and groups and groups[-1][0]["kind"] == "line" and groups[-1][0]["block"] == item["block"]:
            groups[-1].append(item)
        else:
            groups.append([item])

    def text(group):
        return " ".join(i["text"] for i in group)

    def near(a, b):
        top, bottom = sorted((_box(a), _box(b)), key=lambda box: box.y0)
        return bottom.y0 - top.y1 < 40 and min(top.x1, bottom.x1) > max(top.x0, bottom.x0)

    def lines_at(n):
        return 0 <= n < len(groups) and groups[n][0]["kind"] == "line"

    def take(n):
        part = groups.pop(n)
        return text(part), [link for i in part for link in i.get("links", [])]

    n = 0
    while n < len(groups):
        owner = groups[n][0]
        if owner["kind"] == "line":
            n += 1
            continue
        owner.setdefault("notes", [])
        owner.setdefault("links", [])
        frame = groups[n]
        for at in (n - 1, n + 1, n + 2):                 # n + 2: a note can stand before the caption
            if not lines_at(at) or not is_caption(text(groups[at]), owner["kind"]) or not near(frame, groups[at]) and at != n + 2:
                continue
            if at == n + 2 and not (lines_at(n + 1) and NOTE.match(text(groups[n + 1]))):
                continue
            owner["caption"], links = take(at)
            owner["links"] += links
            n -= at < n
            break
        while owner["kind"] == "table" and lines_at(n + 1) and NOTE.match(text(groups[n + 1])) \
                and len(text(groups[n + 1]).split()) <= 60 and _box(groups[n + 1]).y0 - _box(frame).y1 < 70:
            note, links = take(n + 1)
            owner["notes"].append(note)
            owner["links"] += links
        n += 1
    return [i for group in groups for i in group]


def _box(group: list[dict]):
    box = pymupdf.Rect(group[0]["box"])
    for item in group[1:]:
        box |= item["box"]
    return box
