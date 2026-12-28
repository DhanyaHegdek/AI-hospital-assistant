"""Step 1: read a PDF into clean text, one string per page. Tables stay row by row."""
import re
from collections import Counter

import pdfplumber


def _key(line):
    # footers that differ only by page number count as the same line
    return re.sub(r"\d+", "#", line)


def _rows(table):
    """One line per table row, with the column names: 'Item: ICU bed | Fee: Rs. 9,000'."""
    rows = [[" ".join((cell or "").split()) for cell in row] for row in table]
    header, body = rows[0], rows[1:]
    return [" | ".join(f"{h}: {v}" for h, v in zip(header, row) if v) for row in body]


def _page_lines(page):
    """The page's lines from top to bottom, with each table rewritten row by row."""
    tables = page.find_tables()

    def outside_tables(obj):
        x = (obj.get("x0", 0) + obj.get("x1", 0)) / 2
        y = (obj.get("top", 0) + obj.get("bottom", 0)) / 2
        return not any(x0 <= x <= x1 and top <= y <= bottom
                       for x0, top, x1, bottom in (t.bbox for t in tables))

    blocks = [(ln["top"], [ln["text"]]) for ln in page.filter(outside_tables).extract_text_lines()]
    blocks += [(t.bbox[1], _rows(t.extract())) for t in tables]
    return [ln.strip() for _, lines in sorted(blocks, key=lambda b: b[0]) for ln in lines if ln.strip()]


def read_pages(path):
    """Return a list of page texts (index 0 = page 1) with headers/footers removed."""
    with pdfplumber.open(path) as pdf:
        pages = [_page_lines(page) for page in pdf.pages]

    # A line that repeats on most pages is a header or footer, not content
    repeated = set()
    if len(pages) >= 3:
        counts = Counter(_key(ln) for lines in pages for ln in set(map(_key, lines)))
        repeated = {k for k, c in counts.items() if c >= 0.6 * len(pages)}

    cleaned = []
    for lines in pages:
        keep = [ln for ln in lines
                if _key(ln) not in repeated and not re.fullmatch(r"Page \d+( of \d+)?", ln)]
        cleaned.append("\n".join(keep))
    return cleaned