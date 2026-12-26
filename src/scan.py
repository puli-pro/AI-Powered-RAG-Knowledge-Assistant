"""Reads pictures of text on this computer: whole scanned pages, and the words inside figures.

A scanned page is straightened, read, and handed on as words with positions, so the rest of the
parser treats it like any other page. Ruled lines are found too, so ruled tables keep their cells.
"""
import re
from dataclasses import dataclass
from functools import lru_cache
from statistics import median

import numpy as np
import pymupdf

from .layout import in_rows

DPI = 200
STEP = 72 / DPI                  # one pixel, in page points
TILT = 4.0                       # the largest slant that is corrected, in degrees


class ReaderMissing(RuntimeError):
    """The text recognition library is not installed."""


@lru_cache(maxsize=1)
def _reader():
    try:
        from rapidocr import RapidOCR
    except ImportError as error:
        raise ReaderMissing("Reading scans needs the rapidocr package. Run the install command in the README again.") from error
    # Finding lines works as well on a smaller copy (1024 pixels) and is many times faster on a slow
    # or battery-powered computer. The letters are still read at full size.
    return RapidOCR(params={
        "Global.log_level": "error", "Global.use_cls": False, "Global.max_side_len": 4000,
        "Det.limit_type": "max", "Det.limit_side_len": 1024, "EngineConfig.onnxruntime.intra_op_num_threads": 4})


def _picture(page, clip=None) -> np.ndarray:
    """A grey picture of the page, as rows of pixels."""
    pixels = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY, alpha=False, clip=clip)
    return np.frombuffer(pixels.samples, np.uint8).reshape(pixels.h, pixels.stride)[:, :pixels.w]


def _recognise(image: np.ndarray):
    return _reader()(np.repeat(image[:, :, None], 3, axis=2), return_word_box=True)


def _turned(image: np.ndarray, degrees: float) -> np.ndarray:
    import cv2
    height, width = image.shape
    turn = cv2.getRotationMatrix2D((width / 2, height / 2), degrees, 1)
    return cv2.warpAffine(image, turn, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def _straightened(image: np.ndarray) -> np.ndarray:
    """Turn the page until its lines of text are level: that is when rows of pixels differ most."""
    import cv2
    small = cv2.resize(255 - image, None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA)

    def level(degrees):
        rows = _turned(small, degrees).sum(axis=1, dtype=np.float64)
        return float(((rows[1:] - rows[:-1]) ** 2).sum())

    rough = max(np.arange(-TILT, TILT + 0.1, 0.5), key=level)
    fine = max(np.arange(rough - 0.4, rough + 0.41, 0.1), key=level)
    return image if abs(fine) < 0.15 else _turned(image, float(fine))


@dataclass
class ScannedPage:
    """A page after it has been turned the right way up and straightened. Positions are in points."""
    image: np.ndarray
    ink: np.ndarray
    segments: list[dict]
    rules: list[tuple]

    @property
    def rect(self):
        height, width = self.image.shape
        return pymupdf.Rect(0, 0, width * STEP, height * STEP)

    def _cut(self, box, image=None) -> np.ndarray:
        x0, y0, x1, y1 = (int(max(v, 0) / STEP) for v in box)
        return (self.image if image is None else image)[y0:y1, x0:x1]

    def picture(self, box) -> bytes:
        import cv2
        return cv2.imencode(".png", self._cut(box))[1].tobytes()

    def words_in(self, box) -> str:
        return _by_row(_recognise(np.ascontiguousarray(self._cut(box))))

    def look_again(self, cell) -> str:
        """The line finder can miss a single digit in a table cell. If the cell has ink in it, read it directly."""
        inside = cell + (2, 2, -2, -2)
        ink, image = self._cut(inside, self.ink), self._cut(inside)
        ys, xs = np.nonzero(ink)
        if len(ys) < 25 or np.ptp(ys) * STEP < 4:
            return ""
        crop = image[max(ys.min() - 6, 0):ys.max() + 7, max(xs.min() - 6, 0):xs.max() + 7]
        result = _reader()(np.repeat(crop[:, :, None], 3, axis=2), use_det=False, use_cls=False, use_rec=True)
        return _tidy(result.txts[0]) if result.txts and result.scores[0] > 0.6 else ""


def read_page(page) -> ScannedPage:
    image = _picture(page)
    upright = _straightened(image)
    result = _recognise(upright)
    if _sideways(result):        # try both ways up and keep the one that reads better
        tries = [_straightened(np.rot90(image, k).copy()) for k in (1, 3)]
        upright, result = max(((t, _recognise(t)) for t in tries), key=lambda pair: _confidence(pair[1]))
    elif _confidence(result) < 0.8:
        flipped = np.rot90(upright, 2).copy()
        upright, result = max(((upright, result), (flipped, _recognise(flipped))), key=lambda pair: _confidence(pair[1]))
    dark, segments = _ink(upright), _segments(result)
    rules = _ruled(dark, _ink(upright, 0.9))         # also wipes them, so a table's lines are not measured as letters
    for s in segments:
        s["size"], s["stroke"] = _type(dark, s)
    if segments:                 # heavy type is judged against the ordinary type of the same page
        usual = float(np.median([s["stroke"] for s in segments for _ in s["text"].split()]))
        for s in segments:
            s["bold"] = s["stroke"] > 1.3 * usual
    return ScannedPage(upright, dark, segments, rules)


def read_picture(page, clip) -> str:
    """The words inside a figure of a digital page."""
    return _by_row(_recognise(_picture(page, clip)))


def _by_row(result) -> str:
    rows = in_rows(_segments(result))
    return "\n".join("  ".join(s["text"] for s in row) for row in rows)


def _confidence(result) -> float:
    return float(np.mean(result.scores)) if result.scores else 0.0


def _sideways(result) -> bool:
    if result.boxes is None or not len(result.boxes):
        return False
    shapes = [(np.ptp(box[:, 0]), np.ptp(box[:, 1])) for box, text in zip(result.boxes, result.txts) if len(text) > 3]
    return bool(shapes) and sum(h > 1.5 * w for w, h in shapes) > len(shapes) / 2


def _segments(result) -> list[dict]:
    """One entry per run of words. The reader can join two columns, so a wide gap starts a new one."""
    found = []
    for box, line, score in zip(result.boxes if result.boxes is not None else [], result.word_results or [], result.scores or []):
        if score < 0.5 or not line:
            continue
        size = (np.linalg.norm(box[0] - box[3]) + np.linalg.norm(box[1] - box[2])) / 2 * STEP
        run = []
        for text, _, corners in line:
            corners = np.asarray(corners) * STEP
            word = pymupdf.Rect(*corners.min(axis=0), *corners.max(axis=0))
            if run and word.x0 - run[-1][1].x1 > 1.1 * size * 0.75:
                found.append(_segment(run, size))
                run = []
            run.append((text, word))
        found.append(_segment(run, size))
    return [s for s in found if s["text"]]


def _segment(run: list[tuple], size: float) -> dict:
    box = pymupdf.Rect(run[0][1])
    for _, word in run[1:]:
        box |= word
    text = _tidy(" ".join(text for text, _ in run))
    return {"text": text, "box": box, "size": size, "bold": False, "words": run}


def _tidy(text: str) -> str:
    """Two slips the reader makes: a letter o inside a number, and no space after a heading number."""
    text = re.sub(r"(?<![A-Za-z])[$₹€£]?\d[\doO.,:]*(?![A-Za-z])", lambda m: re.sub("[oO]", "0", m[0]), text)
    return re.sub(r"^(\d{1,2})(?=[A-Z][a-z])", r"\1 ", text)         # "1Overview"


def _ink(image: np.ndarray, below: float = 0.8) -> np.ndarray:
    """1 where the page is dark compared with its surroundings, so shadows do not count."""
    import cv2
    return (image < np.minimum(cv2.blur(image, (61, 61)) * below, 190 if below < 0.9 else 225)).astype(np.uint8)


def _type(dark: np.ndarray, segment: dict) -> tuple[float, float]:
    """Type size in points and stroke width in pixels, measured from the ink. The reader's own boxes
    are padded unevenly, too unevenly to tell a heading from a sentence."""
    x0, y0, x1, y1 = (int(max(v, 0) / STEP) for v in segment["box"])
    ink = dark[y0:y1 + 1, x0:x1 + 1]
    rows = ink.sum(axis=1)
    if not rows.any():
        return segment["size"], 0.0
    # The band that small letters fill. An underline is a separate, thinner band.
    dense = np.flatnonzero(rows > 0.5 * np.percentile(rows[rows > 0], 75))
    full = max(np.split(dense, np.flatnonzero(np.diff(dense) > 1) + 1), key=len)
    small = any(c.islower() for c in segment["text"])
    size = (full[-1] - full[0] + 1) * STEP * (2.0 if small else 1.4)
    if not small:                # digits differ in height from font to font, so the box sets the limits
        size = min(max(size, segment["size"] * 0.62), segment["size"] * 0.75)
    edges = np.diff(np.pad(ink[full[0]:full[-1] + 1], ((0, 0), (1, 1))).astype(np.int8), axis=1)
    widths = np.nonzero(edges == -1)[1] - np.nonzero(edges == 1)[1]
    widths = widths[widths <= 14]                        # longer runs are underlines and joined letters
    return float(size), float(widths.mean()) if len(widths) else 0.0


def _grown(strokes: np.ndarray, x: int, y: int, w: int, h: int) -> np.ndarray:
    import cv2
    area = strokes[max(y - 1, 0):y + h + 1, max(x - 1, 0):x + w + 1]
    return cv2.dilate(area, np.ones((3, 3), np.uint8)) > 0


def _ruled(ink: np.ndarray, dark: np.ndarray) -> list[tuple]:
    """Long thin strokes, as (x0, y0, x1, y1). dark also holds faint marks, because hairlines scan
    pale. The strokes are removed from the ink."""
    import cv2
    lines = []
    for across in (True, False):
        length = DPI // 2 if across else DPI // 5
        bridge = np.ones((3, 5) if across else (5, 3), np.uint8)     # joins small breaks and steps
        keep = np.ones((1, length) if across else (length, 1), np.uint8)
        strokes = cv2.morphologyEx(cv2.morphologyEx(dark, cv2.MORPH_CLOSE, bridge), cv2.MORPH_OPEN, keep)
        count, _, stats, _ = cv2.connectedComponentsWithStats(strokes, connectivity=8)
        for x, y, w, h, _ in stats[1:count]:
            patch = dark[y:y + h, x:x + w]
            solid = patch.any(axis=0 if across else 1).mean() > 0.9  # letters in a row leave gaps
            if solid and (h if across else w) <= DPI / 14:
                middle = y + h / 2 if across else x + w / 2
                ends = (x, middle, x + w, middle) if across else (middle, y, middle, y + h)
                lines.append(tuple(value * STEP for value in ends))
                ink[max(y - 1, 0):y + h + 1, max(x - 1, 0):x + w + 1][_grown(strokes, x, y, w, h)] = 0
    # A tall letter in a title is a long upright stroke too, but it does not meet a line across.
    level = [r for r in lines if r[1] == r[3]]
    return level + [r for r in lines if r[0] == r[2]
                    and any(a - 3 <= r[0] <= b + 3 and r[1] - 3 <= y <= r[3] + 3 for a, y, b, _ in level)]
