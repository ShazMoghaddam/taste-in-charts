"""README banner and GitHub social preview, in the report page's style.

Both are drawn as SVG: the page's dark hero, its three stripes (films, books,
songs) and, on the right, the "taste by decade" lines from the real data. They
are then rendered to PNG so the fonts look the same everywhere. Run
`python assets/build.py` after the data changes.
"""

from __future__ import annotations

from html import escape

import pandas as pd

from . import charts
from .site import plus

BG, FG, SUB, LINE = "#120E17", "#F6F2EC", "#ABA4B5", "#2B2433"
GOLD = "#FFC857"
FILMS, BOOKS, MUSIC = "#FF6B5E", "#4FC3C8", "#FF4FA3"
SERIF = "Fraunces, Georgia, serif"
MONO = "JetBrains Mono, DejaVu Sans Mono, monospace"
SANS = "Inter, system-ui, sans-serif"
DECADES = charts.decade_labels(1960, 2020)


def text(x, y, s, size, fill, family=SANS, weight=400, spacing=0, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
        f'letter-spacing="{spacing}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>'
    )


def stripes(w: float) -> str:
    third = w / 3
    return "".join(
        f'<rect x="{i * third:.1f}" y="0" width="{third + 0.5:.1f}" height="6" fill="{c}"/>'
        for i, c in enumerate((FILMS, BOOKS, MUSIC))
    )


def title(x: float, y: float, size: float) -> str:
    """'Taste in Charts', with 'in' in gold italic, as on the page. One text element, so the
    font sets the spacing between the words."""
    return (
        f'<text x="{x}" y="{y}" font-family="{SERIF}" font-size="{size}" font-weight="800" '
        f'letter-spacing="{-size * 0.03:.1f}" fill="{FG}">Taste '
        f'<tspan font-style="italic" font-weight="600" fill="{GOLD}">in</tspan> Charts</text>'
    )


def counts(x: float, y: float, size: float) -> str:
    out, cx = [], x
    for n, word, colour in (
        (len(charts.load("films")), "films", FILMS),
        (len(charts.load("books")), "books", BOOKS),
        (len(charts.load("music")), "songs", MUSIC),
    ):
        big = plus(n)
        out.append(text(cx, y, big, size, colour, SERIF, 800, -size * 0.02))
        out.append(text(cx, y + size * 0.55, word, size * 0.32, SUB, SANS, 600))
        cx += size * (0.62 * len(big) + 0.9)
    return "".join(out)


def shares() -> dict[str, list[float]]:
    """Each list's share per decade, 1960s to 2020s: the lines on the right."""

    def share(decades: pd.Series) -> list[float]:
        counts = decades.value_counts()
        return [counts.get(d, 0) / counts.sum() for d in DECADES]

    films = pd.to_numeric(charts.load("films")["year"]) // 10 * 10
    books = pd.to_numeric(charts.load("books")["year"], errors="coerce").dropna() // 10 * 10
    songs = charts.load("music")["decade"]
    return {
        FILMS: share(films.astype(int).astype(str) + "s"),
        BOOKS: share(books.astype(int).astype(str) + "s"),
        MUSIC: share(songs[songs != ""]),
    }


def lines(x0: float, y0: float, w: float, h: float) -> str:
    """The three taste lines, with a faint grid and the decades along the bottom."""
    data = shares()
    top = max(max(v) for v in data.values())
    step = w / (len(DECADES) - 1)
    out = []
    for i, d in enumerate(DECADES):
        x = x0 + i * step
        out.append(
            f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y0}" y2="{y0 + h}" stroke="{LINE}" '
            'stroke-dasharray="2 5"/>'
        )
        out.append(text(f"{x:.1f}", y0 + h + 24, d, 12, SUB, MONO, 500, 1, "middle"))
    for colour, values in data.items():
        pts = [(x0 + i * step, y0 + h - v / top * h) for i, v in enumerate(values)]
        path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(
            f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="3.5" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )
        out.extend(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{BG}" stroke="{colour}" '
            'stroke-width="2.5"/>'
            for x, y in pts
        )
    return "".join(out)


def svg(w: int, h: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f'<rect width="{w}" height="{h}" fill="{BG}"/>{stripes(w)}{body}</svg>\n'
    )


def banner() -> str:
    """1280 x 400, for the top of the README."""
    body = (
        text(64, 92, "A PERSONAL ALMANAC · FILMS, BOOKS AND SONGS", 13, SUB, MONO, 500, 2.6)
        + title(62, 190, 84)
        + counts(64, 300, 54)
        + lines(760, 96, 456, 220)
    )
    return svg(1280, 400, body)


def social_preview() -> str:
    """1280 x 640, GitHub's size for the repo's social preview."""
    body = (
        text(80, 120, "A PERSONAL ALMANAC · FILMS, BOOKS AND SONGS", 16, SUB, MONO, 500, 3)
        + title(76, 240, 112)
        + counts(80, 380, 64)
        + lines(80, 448, 1120, 120)
        + text(1200, 120, "SHAZ MOGHADDAM · LONDON", 14, SUB, MONO, 500, 2.4, "end")
    )
    return svg(1280, 640, body)
