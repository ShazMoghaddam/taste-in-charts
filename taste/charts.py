"""Every chart in the report, drawn with Bezel Charts in light and dark themes.

Each section has its own colour mood, used on every chart in it:

- Films: cinema. Deep reds, gold and amber, like a theatre's curtain and marquee.
- Books: paper and ink. Teal, ochre and terracotta.
- Music: neon. Magenta, electric blue and lime.

The "across all three" charts use each section's lead colour, so films, books
and songs keep the same colour wherever they meet. Each builder takes a theme
and returns a Chart; build_all() saves every chart to charts/ as
<name>-<theme>.svg, plus a data snapshot (.spec.json) for CI.
"""

from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Callable

import bezel_charts as bc
import pandas as pd

from .config import PROCESSED, ROOT

CHARTS = ROOT / "charts"
THEMES = ("light", "dark")
WIDE = 760
HALF = 372

# fmt: off
PALETTES = {
    "films": {
        "light": ["#B3261E", "#D9952B", "#7A1F3D", "#E0662E", "#9C6B1F", "#5C2A1E", "#C94F6D", "#8A4B2A"],  # noqa: E501
        "dark": ["#FF6B5E", "#FFC857", "#E86A9A", "#FF9A5A", "#E6B866", "#D9967A", "#FF8FB0", "#C98B6B"],  # noqa: E501
    },
    "books": {
        "light": ["#0F7C80", "#C8902A", "#C1583A", "#2B3A55", "#5E7F4E", "#7D4E6D", "#3C8DAE"],
        "dark": ["#4FC3C8", "#F2C063", "#F08A6A", "#8FA6D6", "#A6C98F", "#C792B8", "#7FC8E8"],
    },
    "music": {
        "light": ["#D6247A", "#2563EB", "#5E9A0D", "#7C3AED", "#0891B2", "#EA580C", "#DB2777", "#4F46E5"],  # noqa: E501
        "dark": ["#FF4FA3", "#5B9BFF", "#A3E635", "#B388FF", "#22D3EE", "#FF8A3D", "#F472B6", "#818CF8"],  # noqa: E501
    },
}
# fmt: on


def colours(section: str, theme: str, n: int) -> list[str]:
    """n colours from a section's palette, repeating if needed (one per bar or slice)."""
    p = PALETTES[section][theme]
    return [p[i % len(p)] for i in range(n)]


def lead(section: str, theme: str) -> str:
    return PALETTES[section][theme][0]


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"{name}.csv", dtype=str, keep_default_na=False)


def split(column: pd.Series) -> Counter:
    """Count every name in a '; '-separated column."""
    return Counter(x for v in column for x in v.split("; ") if x)


def decade_labels(start: int, end: int) -> list[str]:
    return [f"{d}s" for d in range(start, end + 1, 10)]


# Films ----------------------------------------------------------------------


def films_by_decade(theme: str) -> bc.Chart:
    years = pd.to_numeric(load("films")["year"])
    counts = (years // 10 * 10).value_counts()
    labels = decade_labels(1960, 2020)
    values = [int(counts.get(int(d[:4]), 0)) for d in labels]
    return bc.bars(
        values,
        labels=labels,
        heading="Films by decade",
        show_values=True,
        color=colours("films", theme, len(values)),
        theme=theme,
        width=HALF,
    )


def actors(theme: str) -> bc.Chart:
    top = [(a, n) for a, n in split(load("films")["lead_actors"]).most_common() if n >= 3]
    return bc.pictogram(
        [n for _, n in top],
        labels=[a for a, _ in top],
        heading="Actors who keep coming up · films",
        color=colours("films", theme, len(top)),
        theme=theme,
        width=WIDE,
    )


def true_stories(theme: str) -> bc.Chart:
    films = load("films")
    share = round(100 * (films["true_story"] == "True").mean())
    return bc.ring(
        [share],
        labels=["True stories"],
        heading="Films based on true stories",
        suffix="%",
        color=[lead("films", theme)],
        theme=theme,
        width=HALF,
    )


def oscars(theme: str) -> bc.Chart:
    films = load("films")
    films["won"] = films["oscars_won"].astype(int)
    films["nominated"] = films["oscar_nominations"].astype(int)
    top = films[films["nominated"] > 0].sort_values(["won", "nominated"], ascending=False).head(8)
    return bc.bullet(
        top["won"].tolist(),
        targets=top["nominated"].tolist(),
        labels=top["title"].tolist(),
        heading="Oscars won, against nominations",
        series=["Won", "Nominated"],
        max=int(top["nominated"].max()),
        color=colours("films", theme, len(top)),
        theme=theme,
        width=WIDE,
    )


def runtimes(theme: str) -> bc.Chart:
    minutes = pd.to_numeric(load("films")["runtime_min"], errors="coerce").dropna()
    return bc.histogram(
        minutes.astype(int).tolist(),
        heading="Running times · minutes",
        mark="median",
        color=[PALETTES["films"][theme][1]],
        theme=theme,
        width=HALF,
    )


def year_vs_runtime(theme: str) -> bc.Chart:
    films = load("films")
    films["minutes"] = pd.to_numeric(films["runtime_min"], errors="coerce")
    films = films.dropna(subset=["minutes"])
    points = pd.DataFrame(
        {
            "Year": films["year"].astype(int),
            "Minutes": films["minutes"].astype(int),
            "Film": films["title"],
        }
    )
    return bc.scatter(
        points,
        x="Year",
        y="Minutes",
        label="Film",
        x_years=True,
        heading="Year against running time",
        trend=True,
        color=[PALETTES["films"][theme][2]],
        theme=theme,
        width=HALF,
    )


def film_genres(theme: str) -> bc.Chart:
    counts = split(load("films")["genres"])
    # "Drama film" is on nearly every film, so it says nothing; leave it out.
    counts.pop("drama film", None)
    top = counts.most_common(8)
    return bc.bars(
        [n for _, n in top],
        labels=[g.removesuffix(" film").capitalize() for g, _ in top],
        heading="Genres beyond drama · films",
        horizontal=True,
        show_values=True,
        color=colours("films", theme, len(top)),
        theme=theme,
        width=WIDE,
    )


# Books ----------------------------------------------------------------------

THEME_ORDER = [
    "Calm and wellbeing",
    "Meaning and philosophy",
    "Mindset and habits",
    "Mind and behaviour",
    "Relationships",
    "Society and the world",
    "Fiction",
]


# Short names so the radar's spoke labels fit.
THEME_SHORT = {
    "Calm and wellbeing": "Calm",
    "Meaning and philosophy": "Meaning",
    "Mindset and habits": "Mindset",
    "Mind and behaviour": "Psychology",
    "Relationships": "Relationships",
    "Society and the world": "Society",
    "Fiction": "Fiction",
}


def book_themes(theme: str) -> bc.Chart:
    counts = load("books")["theme"].value_counts()
    return bc.radar(
        [int(counts.get(t, 0)) for t in THEME_ORDER],
        labels=[THEME_SHORT[t] for t in THEME_ORDER],
        heading="What the books are about",
        show_values=True,
        color=[lead("books", theme)],
        theme=theme,
        width=HALF,
    )


def fiction(theme: str) -> bc.Chart:
    counts = load("books")["kind"].value_counts()
    return bc.pie(
        [int(counts.get("non-fiction", 0)), int(counts.get("fiction", 0))],
        labels=["Non-fiction", "Fiction"],
        heading="Fiction or not",
        color=colours("books", theme, 2),
        theme=theme,
        width=HALF,
    )


def books_by_decade(theme: str) -> bc.Chart:
    years = pd.to_numeric(load("books")["year"], errors="coerce").dropna()
    counts = (years // 10 * 10).value_counts()
    labels = decade_labels(1940, 2020)
    return bc.area(
        [int(counts.get(int(d[:4]), 0)) for d in labels],
        labels=labels,
        heading="When the books came out",
        show_values=True,
        straight=True,
        color=[PALETTES["books"][theme][2]],
        theme=theme,
        width=WIDE,
    )


# Music ----------------------------------------------------------------------


def music_decades() -> pd.DataFrame:
    """Songs per decade (counting rough decades), by playlist."""
    music = load("music")
    dated = music[music["decade"] != ""]
    table = pd.crosstab(dated["decade"], dated["playlist"])
    return table.reindex(decade_labels(1960, 2020), fill_value=0)


def songs_by_decade(theme: str) -> bc.Chart:
    table = music_decades()
    return bc.area(
        [table["Play list"].tolist(), table["Irani"].tolist()],
        labels=table.index.tolist(),
        series=["Play list", "Irani"],
        stacked=True,
        heading="Songs by decade",
        color=colours("music", theme, 2),
        theme=theme,
        width=WIDE,
    )


def genre_families(theme: str) -> bc.Chart:
    families = load("music")["genre_family"]
    # Persian rap and the rappers who mix in R&B are one scene: one box, not two slivers.
    families = families.replace({"Persian hip-hop and R&B": "Persian hip-hop"})
    counts = families[families != ""].value_counts()
    return bc.treemap(
        counts.tolist(),
        labels=counts.index.tolist(),
        heading="Music by genre",
        color=colours("music", theme, len(counts)),
        theme=theme,
        width=WIDE,
    )


def solo_or_featuring(theme: str) -> bc.Chart:
    collab = (load("music")["collaboration"] == "True").sum()
    total = len(load("music"))
    return bc.donut(
        [int(total - collab), int(collab)],
        labels=["Solo", "Featuring"],
        heading="Solo or featuring",
        color=colours("music", theme, 2),
        theme=theme,
        width=HALF,
    )


def collaboration_pairs(size: int = 10) -> tuple[list[str], list[list[int]]]:
    """The tightest circles of artists, and how often each pair shares a song.

    Artists who share songs form circles (Timbaland's, the Persian rap trio's).
    Whole circles are added, busiest first, while they fit in `size` names, so
    the grid shows groups that really sing together rather than scattered
    one-offs. Ties are broken by name, so the chart never changes by chance.
    """
    music = load("music")
    pairs: Counter = Counter()
    for _, row in music.iterrows():
        names = sorted({row["artist"], *[x for x in row["featured"].split("; ") if x]})
        for a, b in itertools.combinations(names, 2):
            pairs[(a, b)] += 1

    circle: dict[str, str] = {}

    def root(n: str) -> str:
        while circle.setdefault(n, n) != n:
            n = circle[n]
        return n

    for a, b in pairs:
        circle[root(a)] = root(b)
    weight: Counter = Counter()
    for (a, b), n in pairs.items():
        weight[a] += n
        weight[b] += n
    circles: dict[str, list[str]] = {}
    for n in sorted(weight, key=lambda n: (-weight[n], n)):
        circles.setdefault(root(n), []).append(n)
    ranked = sorted(circles.values(), key=lambda c: (-sum(weight[n] for n in c), len(c), c[0]))
    names: list[str] = []
    for c in ranked:
        if len(names) + len(c) <= size:
            names += c
    grid = [[pairs.get(tuple(sorted((a, b))), 0) for b in names] for a in names]
    return names, grid


def collaborations(theme: str) -> bc.Chart:
    names, grid = collaboration_pairs()
    return bc.matrix(
        grid,
        labels=names,
        rows=names,
        heading="The tightest circle of artists · songs together",
        show_values=True,
        color=[lead("music", theme)],
        theme=theme,
        width=WIDE,
    )


def not_in_english(theme: str) -> bc.Chart:
    languages = load("music")["language"].value_counts()
    others = languages.drop("English")
    return bc.progress(
        others.tolist(),
        labels=others.index.tolist(),
        max=int(languages.sum()),
        heading="Songs not in English",
        color=colours("music", theme, len(others)),
        theme=theme,
        width=HALF,
    )


def persian_eras(theme: str) -> bc.Chart:
    music = load("music")
    persian = music[(music["language"] == "Persian") & (music["decade"] != "")].copy()
    persian["family"] = persian["genre_family"].map(
        lambda g: "New wave (hip-hop)" if "hip-hop" in g else "Classic (pop)"
    )
    table = pd.crosstab(persian["decade"], persian["family"])
    table = table.reindex(decade_labels(1970, 2020), fill_value=0)
    return bc.bars(
        [table["Classic (pop)"].tolist(), table["New wave (hip-hop)"].tolist()],
        labels=table.index.tolist(),
        series=["Classic (pop)", "New wave (hip-hop)"],
        heading="Persian songs: classic and new wave",
        color=[PALETTES["music"][theme][3], PALETTES["music"][theme][2]],
        theme=theme,
        width=WIDE,
    )


# Across all three ------------------------------------------------------------


def taste_by_decade(theme: str) -> bc.Chart:
    labels = decade_labels(1940, 2020)

    def share(decades: pd.Series) -> list[float]:
        counts = decades.value_counts()
        total = counts.sum()
        return [round(100 * counts.get(d, 0) / total, 1) for d in labels]

    films = pd.to_numeric(load("films")["year"]) // 10 * 10
    books = pd.to_numeric(load("books")["year"], errors="coerce").dropna() // 10 * 10
    songs = load("music")["decade"]
    return bc.line(
        [
            share(films.astype(int).astype(str) + "s"),
            share(books.astype(int).astype(str) + "s"),
            share(songs[songs != ""]),
        ],
        labels=labels,
        series=["Films", "Books", "Songs"],
        heading="Taste by decade · share of each list",
        suffix="%",
        markers=True,
        straight=True,
        color=[lead("films", theme), lead("books", theme), lead("music", theme)],
        theme=theme,
        width=WIDE,
    )


def country_counts() -> pd.DataFrame:
    """Countries behind the lists: films by where they were made, books by the
    author's nationality, and songs by where the lead artist comes from (each
    artist once). Joint productions and dual nationals count for every country."""
    films = split(load("films")["countries"])
    books = split(load("books")["author_countries"])
    music = load("music").drop_duplicates("artist")
    artists = Counter(c for c in music["artist_country"] if c)
    table = pd.DataFrame({"Films": films, "Books": books, "Artists": artists}).fillna(0).astype(int)
    table["total"] = table.sum(axis=1)
    return table.sort_index().sort_values("total", ascending=False, kind="stable")


def countries(theme: str) -> bc.Chart:
    top = country_counts().head(10)
    return bc.bars(
        [top["Films"].tolist(), top["Books"].tolist(), top["Artists"].tolist()],
        labels=top.index.tolist(),
        series=["Films", "Books", "Artists"],
        stacked=True,
        horizontal=True,
        heading="Where it all comes from · top 10 countries",
        color=[lead("films", theme), lead("books", theme), lead("music", theme)],
        theme=theme,
        width=WIDE,
    )


BUILDERS: dict[str, Callable[[str], bc.Chart]] = {
    "films-by-decade": films_by_decade,
    "true-stories": true_stories,
    "actors": actors,
    "oscars": oscars,
    "runtimes": runtimes,
    "year-vs-runtime": year_vs_runtime,
    "film-genres": film_genres,
    "book-themes": book_themes,
    "fiction": fiction,
    "books-by-decade": books_by_decade,
    "songs-by-decade": songs_by_decade,
    "genre-families": genre_families,
    "solo-or-featuring": solo_or_featuring,
    "collaborations": collaborations,
    "not-in-english": not_in_english,
    "persian-eras": persian_eras,
    "taste-by-decade": taste_by_decade,
    "countries": countries,
}


def build_all() -> dict[str, str]:
    """Save every chart in both themes. Returns {name: alt text} (from the light chart)."""
    CHARTS.mkdir(exist_ok=True)
    alts = {}
    for name, build in BUILDERS.items():
        for theme in THEMES:
            chart = build(theme)
            # The data snapshot (.spec.json) beside each chart lets the Redraw charts workflow
            # tell a change in the data from a change in how Bezel Charts draws.
            chart.save(CHARTS / f"{name}-{theme}.svg", spec=True)
            if theme == "light":
                alts[name] = chart.alt
    return alts
