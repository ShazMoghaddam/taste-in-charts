"""The GitHub Pages report: one page built from data/processed and charts/.

data/build.py calls build() after the data and charts, so the page always
matches them. Output goes to docs/ (served by GitHub Pages): docs/index.html
and docs/charts/*.svg. The layout and styles live in templates/report.html;
this module fills in the words and numbers.

Every number on the page is worked out here from the data, so a new film,
book or song updates the headlines and takeaways too.
"""

from __future__ import annotations

import math
import re
import shutil
from html import escape, unescape
from pathlib import Path

import pandas as pd
import yaml

from . import charts
from .config import DATA, ROOT

DOCS = ROOT / "docs"
README = ROOT / "README.md"
MARKERS = ("<!-- charts:start -->", "<!-- charts:end -->")
TEMPLATE = Path(__file__).parent / "templates" / "report.html"
REPO = "https://github.com/ShazMoghaddam/taste-in-charts"
SITE = "https://shazmoghaddam.github.io/taste-in-charts/"
WEBSITE = "https://shazmoghaddam.github.io/"
LINKEDIN = "https://www.linkedin.com/in/shazmoghaddam/"
WORLD_MAP = "https://shazmoghaddam.github.io/world-map/"

# ISO 3166 alpha-3 codes, for colouring the World Map.
ISO3 = {
    "Algeria": "DZA", "Argentina": "ARG", "Australia": "AUS", "Austria": "AUT",
    "Barbados": "BRB", "Belgium": "BEL", "Brazil": "BRA", "Canada": "CAN",
    "Denmark": "DNK", "France": "FRA", "Germany": "DEU", "Hong Kong": "HKG",
    "Iran": "IRN", "Ireland": "IRL", "Israel": "ISR", "Italy": "ITA",
    "Jamaica": "JAM", "Japan": "JPN", "Netherlands": "NLD", "Nigeria": "NGA",
    "South Korea": "KOR", "Spain": "ESP", "Sweden": "SWE", "Switzerland": "CHE",
    "Turkey": "TUR", "United Kingdom": "GBR", "United States": "USA",
}  # fmt: skip


# Small helpers -----------------------------------------------------------------


def plus(n: int) -> str:
    """Counts as round milestones, so the page needn't change with every addition: 64 -> 60+."""
    step = 100 if n >= 1000 else 10
    return f"{n // step * step:,}+" if n >= 10 else str(n)


def share(part: int, whole: int) -> str:
    """A friendly share, such as "1 in 3" or "a quarter"."""
    ratio = part / whole
    for words, value in (
        ("half", 1 / 2),
        ("a third", 1 / 3),
        ("a quarter", 1 / 4),
        ("a fifth", 1 / 5),
    ):
        if abs(ratio - value) < 0.025:
            return words
    return f"{round(100 * ratio)}%"


def one_in(part: int, whole: int) -> str:
    return f"1 in {round(whole / part)}"


def picture(name: str, alt: str) -> str:
    """The chart in the reader's theme: dark SVG for dark mode, light otherwise."""
    return (
        "<picture>"
        f'<source srcset="charts/{name}-dark.svg" media="(prefers-color-scheme: dark)">'
        f'<img src="charts/{name}-light.svg" alt="{escape(alt)}" loading="lazy">'
        "</picture>"
    )


def card(name: str, takeaway: str, alts: dict[str, str], wide: bool = False) -> str:
    """A chart and its takeaway. Charts drawn at full width span both columns."""
    svg = (charts.CHARTS / f"{name}-light.svg").read_text(encoding="utf-8")[:400]
    wide = wide or f'width="{charts.WIDE}"' in svg
    cls = "card card--wide" if wide else "card"
    caption = f"<figcaption>{takeaway}</figcaption>"
    return f'<figure class="{cls}">{picture(name, alts[name])}{caption}</figure>'


def row(*cells: str) -> str:
    """A table row from cells that are already HTML."""
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def spans(*cells: str) -> str:
    return "".join(f"<span>{c}</span>" for c in cells)


UNKNOWN = '<span class="muted">Unknown</span>'


NUMBERS = {2: "two", 3: "three", 4: "four", 5: "five"}


def and_list(items: list[str]) -> str:
    items = [escape(i) for i in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def link(text: str, url: str) -> str:
    return f'<a href="{escape(url)}">{escape(text)}</a>' if url else escape(text)


def names(value: str) -> str:
    return escape(value.replace("; ", ", "))


# The facts the words are built from ---------------------------------------------------


def facts() -> dict:
    films = charts.load("films")
    books = charts.load("books")
    music = charts.load("music")
    f_years = pd.to_numeric(films["year"])
    f_decades = (f_years // 10 * 10).value_counts()
    s_decades = music.loc[music["decade"] != "", "decade"].value_counts()
    b_years = pd.to_numeric(books["year"], errors="coerce").dropna()
    b_decades = (b_years // 10 * 10).value_counts()
    actors = charts.split(films["lead_actors"]).most_common()
    directors = charts.split(films["directors"]).most_common()
    minutes = pd.to_numeric(films["runtime_min"], errors="coerce").dropna()
    true = films["true_story"] == "True"
    won = films["oscars_won"].astype(int)
    noms = films["oscar_nominations"].astype(int)
    oscar_films = films[noms > 0]
    themes = books["theme"].value_counts()
    languages = music["language"].value_counts()
    families = music["genre_family"].replace({"Persian hip-hop and R&B": "Persian hip-hop"})
    families = families[families != ""].value_counts()
    persian = music[music["language"] == "Persian"]
    persian_rap = persian["genre_family"].str.contains("hip-hop")
    persian_dated = persian[persian["decade"] != ""]
    rap_decades = persian_dated.loc[persian_dated["genre_family"].str.contains("hip-hop"), "decade"]
    collab = music["collaboration"] == "True"
    artists = music["artist"].value_counts()
    playlist_decades = charts.music_decades()
    circle, _ = charts.collaboration_pairs()
    countries = charts.country_counts()
    corr = pd.Series(f_years[minutes.index]).corr(minutes)
    top_genres = charts.split(films["genres"])
    top_genres.pop("drama film", None)
    return {
        "films": films, "books": books, "music": music,
        "n_films": len(films), "n_books": len(books), "n_songs": len(music),
        "film_top_decade": int(f_decades.idxmax()), "film_top_decade_n": int(f_decades.max()),
        "films_90s_00s": int(f_decades.get(1990, 0) + f_decades.get(2000, 0)),
        "song_top_decade": s_decades.idxmax(), "song_top_decade_n": int(s_decades.max()),
        "songs_undated": int((music["decade"] == "").sum()),
        "book_top_decade": int(b_decades.idxmax()), "book_top_decade_n": int(b_decades.max()),
        "books_since_2010": int((b_years >= 2010).sum()), "books_dated": len(b_years),
        "oldest_book": books.loc[pd.to_numeric(books["year"], errors="coerce").idxmin()],
        "actors": actors, "directors": directors,
        "minutes": minutes, "median_minutes": float(minutes.median()),
        "shortest": films.loc[minutes.idxmin()], "longest": films.loc[minutes.idxmax()],
        "corr": corr,
        "true": int(true.sum()),
        "oscars_won": int(won.sum()), "oscar_noms": int(noms.sum()),
        "oscar_films": len(oscar_films), "oscar_winners": int((won > 0).sum()),
        "most_oscars": films.loc[won.idxmax()],
        "top_genres": top_genres.most_common(3),
        "themes": themes, "fiction": int((books["kind"] == "fiction").sum()),
        "languages": languages, "not_english": int((music["language"] != "English").sum()),
        "families": families,
        "persian": len(persian), "persian_rap": int(persian_rap.sum()),
        "rap_2020s": int((rap_decades == "2020s").sum()), "rap_dated": len(rap_decades),
        "collab": int(collab.sum()),
        "top_artists": artists[artists == artists.max()].index.tolist(),
        "top_artist_n": int(artists.max()),
        "playlist_decades": playlist_decades,
        "irani": int((music["playlist"] == "Irani").sum()),
        "circle": circle,
        "countries": countries,
        "covers": music[music["cover_of"] != ""],
        "peaks": {
            "Films": f"{int(f_decades.idxmax())}s",
            "Songs": s_decades.idxmax(),
            "Books": f"{int(b_decades.idxmax())}s",
        },
    }  # fmt: skip


def headlines(f: dict) -> list[tuple[str, str, str]]:
    """(big number, what it means, section colour) for the hero."""
    actor, n = f["actors"][0]
    non_fiction = f"{f['n_books'] - f['fiction']} of {f['n_books']}"
    out = [
        (one_in(f["true"], f["n_films"]), "films is based on a true story", "var(--films)"),
        (str(n), f"films star {actor}, more than any other actor", "var(--films)"),
        (non_fiction, "books are non-fiction", "var(--books)"),
        (one_in(f["collab"], f["n_songs"]), "songs features another artist", "var(--music)"),
        (one_in(f["persian"], f["n_songs"]), "songs is sung in Persian", "var(--music)"),
    ]
    if f["song_top_decade"] == f"{f['film_top_decade']}s":
        out.append((f["song_top_decade"], "is the top decade for films and songs", "var(--across)"))
    return out


# Sections: each chart with a one-line takeaway, worked out from the data ------------------


def films_section(f: dict, alts: dict) -> str:
    actor, actor_n = f["actors"][0]
    runner_n = f["actors"][1][1]
    runners = [a for a, n in f["actors"][1:] if n == runner_n]
    best = f["most_oscars"]
    short, long = f["shortest"], f["longest"]
    genres = and_list([g.removesuffix(" film") for g, _ in f["top_genres"]])
    r = f["corr"]
    slope = "a little shorter" if r < -0.05 else "a little longer" if r > 0.05 else "no longer"
    return "".join(
        [
            card(
                "films-by-decade",
                f"<strong>The {f['film_top_decade']}s lead</strong> with "
                f"{f['film_top_decade_n']} films. The 1990s and 2000s together hold "
                f"{f['films_90s_00s']} of the {f['n_films']}.",
                alts,
            ),
            card(
                "true-stories",
                f"<strong>{f['true']} of {f['n_films']} films</strong> are based on real people "
                "or events, from biopics to heists.",
                alts,
            ),
            card(
                "actors",
                f"<strong>{escape(actor)}</strong> leads {actor_n} films. {and_list(runners)} "
                f"follow with {runner_n} each. Each dot is a film where they're one of the top "
                "three billed.",
                alts,
            ),
            card(
                "oscars",
                f"<strong>{f['oscars_won']} Oscars from {f['oscar_noms']} nominations</strong> "
                f"across {f['oscar_films']} films. {escape(best['title'])} won the most, "
                f"{best['oscars_won']} of its {best['oscar_nominations']}. The bar is the wins, "
                "the line the nominations.",
                alts,
            ),
            card(
                "runtimes",
                f"<strong>A median of {f['median_minutes']:.0f} minutes.</strong> "
                f"{escape(short['title'])} is the shortest at {short['runtime_min']}, "
                f"{escape(long['title'])} the longest at {long['runtime_min']}.",
                alts,
            ),
            card(
                "year-vs-runtime",
                f"<strong>Older films aren't longer here.</strong> Newer ones run {slope}, "
                f"but the link is weak (r = {r:.2f}).",
                alts,
            ),
            card(
                "film-genres",
                f"<strong>After drama, the most common genres are {genres}.</strong> Most films "
                "have more than one genre, so they count once in each.",
                alts,
            ),
        ]
    )


def books_section(f: dict, alts: dict) -> str:
    themes = f["themes"]
    top = themes[themes == themes.max()].index.tolist()
    if len(top) > 1:
        words = and_list([charts.THEME_SHORT[t].lower() for t in top])
        lead = (
            f"<strong>{NUMBERS.get(len(top), str(len(top))).capitalize()} themes tie at the "
            f"top</strong>, with {themes.max()} books each: {words}."
        )
    else:
        lead = f"<strong>{escape(top[0])}</strong> leads, with {themes.max()} books."
    novels = f["books"].loc[f["books"]["kind"] == "fiction", "title"].tolist()
    oldest = f["oldest_book"]
    return "".join(
        [
            card("book-themes", lead + " Each book has one main theme.", alts),
            card(
                "fiction",
                f"<strong>{f['n_books'] - f['fiction']} of {f['n_books']} are "
                f"non-fiction.</strong> The novels: {and_list(novels)}.",
                alts,
            ),
            card(
                "books-by-decade",
                f"<strong>{f['books_since_2010']} of {f['books_dated']}</strong> dated books "
                f"came out since 2010. The oldest is {escape(oldest['title'])}, "
                f"from {oldest['year']}.",
                alts,
            ),
        ]
    )


def music_section(f: dict, alts: dict) -> str:
    fam = f["families"]
    irani_peak = f["playlist_decades"]["Irani"].idxmax()
    langs = f["languages"].drop("English")
    others = [lang for lang in langs.index if lang != "Persian"]
    a, b, c = (escape(n) for n in f["circle"][:3])
    return "".join(
        [
            card(
                "songs-by-decade",
                f"<strong>The {f['song_top_decade']} lead</strong> with "
                f"{f['song_top_decade_n']} songs. The Irani playlist peaks later, in the "
                f"{irani_peak}. {f['songs_undated']} songs without a known decade are left out.",
                alts,
            ),
            card(
                "genre-families",
                f"<strong>{escape(fam.index[0])} and {escape(fam.index[1].lower())}</strong> "
                f"lead, with {fam.iloc[0]} and {fam.iloc[1]} songs. Each song sits in one broad "
                "family.",
                alts,
            ),
            card(
                "solo-or-featuring",
                f"<strong>{f['collab']} songs ({share(f['collab'], f['n_songs'])})</strong> "
                "feature another artist.",
                alts,
            ),
            card(
                "not-in-english",
                f"<strong>{f['not_english']} songs aren't in English.</strong> "
                f"{langs['Persian']} are in Persian, plus {and_list(others)}.",
                alts,
            ),
            card(
                "persian-eras",
                f"<strong>Persian rap is the new wave.</strong> {f['rap_2020s']} of the "
                f"{f['rap_dated']} dated Persian rap songs are from the 2020s; the classics "
                "are pop.",
                alts,
            ),
            card(
                "collaborations",
                f"<strong>The tightest circle is Persian rap.</strong> {a}, {b} and {c} trade "
                "verses most. Each square counts the songs two artists share.",
                alts,
            ),
        ]
    )


def across_section(f: dict, alts: dict) -> str:
    c = f["countries"]
    us, uk = c.loc["United States", "total"], c.loc["United Kingdom", "total"]
    beyond = c.drop(["United States", "United Kingdom"]).head(1)
    peaks = f["peaks"]
    together = [k for k, d in peaks.items() if d == peaks["Films"]]
    apart = [k for k in peaks if k not in together]
    names_ = and_list([k.lower() for k in together])
    lead = f"<strong>{names_[0].upper()}{names_[1:]} peak together in the {peaks['Films']}</strong>"
    rest = "".join(f"; {k.lower()} peak in the {peaks[k]}" for k in apart)
    return "".join(
        [
            card(
                "taste-by-decade",
                f"{lead}{rest}. Each line is a share of its own list, so they compare fairly.",
                alts,
            ),
            card(
                "countries",
                f"<strong>The US and UK dominate</strong>, with {us} and {uk} films, books and "
                f"artists. "
                f"{escape(beyond.index[0])} comes next, with {beyond['total'].iloc[0]}.",
                alts,
            ),
        ]
    )


def map_message(f: dict) -> dict:
    """The World Map's choropleth message: each country's share, square-rooted so one
    big country doesn't wash out the rest, plus its counts as hover text."""
    c = f["countries"]
    top = math.sqrt(c["total"].max())
    values, tips = {}, {}
    for country, r in c.iterrows():
        if country not in ISO3:
            continue
        iso = ISO3[country]
        values[iso] = round(math.sqrt(r["total"]) / top, 3)
        parts = [(r["Films"], "film"), (r["Books"], "book"), (r["Artists"], "artist")]
        tips[iso] = ", ".join(f"{n} {word}{'s' if n != 1 else ''}" for n, word in parts if n)
    return {"values": values, "tips": tips}


def map_list(f: dict) -> str:
    rows = "".join(
        f"<li>{spans(escape(k), r['Films'], r['Books'], r['Artists'])}</li>"
        for k, r in f["countries"].iterrows()
    )
    head = f'<li class="head">{spans("Country", "Films", "Books", "Artists")}</li>'
    return f'<ol class="countries">{head}{rows}</ol>'


def pairings(f: dict) -> str:
    pairs = yaml.safe_load((DATA / "pairings.yaml").read_text(encoding="utf-8")) or []
    films = f["films"].set_index("title")
    books = f["books"].set_index("title")
    out = []
    for p in pairs:
        film, book = films.loc[p["film"]], books.loc[p["book"]]
        film_line = f"<span>Film</span>{escape(p['film'])} <em>{film['year']}</em>"
        book_line = f"<span>Book</span>{escape(p['book'])} <em>{names(book['author'])}</em>"
        out.append(
            '<article class="pair">'
            f'<p class="pair__film">{film_line}</p>'
            f'<p class="pair__book">{book_line}</p>'
            f'<p class="pair__note">{escape(p["note"])}</p>'
            "</article>"
        )
    return "".join(out)


# Lists ---------------------------------------------------------------------------------


def film_rows(films: pd.DataFrame) -> str:
    rows = []
    for _, r in films.sort_values(["year", "title"]).iterrows():
        badge = '<span class="badge">True story</span>' if r["true_story"] == "True" else ""
        oscars = (
            f"{r['oscars_won']} of {r['oscar_nominations']}"
            if r["oscar_nominations"] != "0"
            else ""
        )
        title = (
            f"{link(r['title'], r['wikipedia'])}{badge}<small>{escape(r['description'])}</small>"
        )
        rows.append(
            row(
                title,
                r["year"],
                names(r["directors"]),
                names(r["lead_actors"]),
                r["runtime_min"],
                oscars,
            )
        )
    return "".join(rows)


def book_rows(books: pd.DataFrame) -> str:
    rows = []
    for _, r in books.sort_values("title").iterrows():
        title = f"{link(r['title'], r['wikipedia'])}<small>{escape(r['description'])}</small>"
        rows.append(
            row(
                title,
                names(r["author"]) or UNKNOWN,
                r["year"] or UNKNOWN,
                escape(r["theme"]),
                names(r["author_countries"]),
            )
        )
    return "".join(rows)


def song_year(r: pd.Series) -> str:
    if r["year"]:
        return str(r["year"])
    if r["decade"]:
        return f'<span class="muted" title="Rough decade">{r["decade"]}</span>'
    return UNKNOWN


def song_rows(music: pd.DataFrame) -> str:
    rows = []
    for _, r in music.sort_values(
        ["playlist", "artist", "title"], key=lambda s: s.str.lower()
    ).iterrows():
        cover = (
            f"<small>Cover of {names(r['cover_of'])} ({r['original_year']})</small>"
            if r["cover_of"]
            else ""
        )
        rows.append(
            row(
                escape(r["title"]) + cover,
                escape(r["artist"]),
                names(r["featured"]),
                song_year(r),
                escape(r["genre_family"]),
                escape(r["language"]),
                escape(r["playlist"]),
            )
        )
    return "".join(rows)


# The page ----------------------------------------------------------------------------


def footer(copy: bool = False) -> str:
    """The footer's content. The copy sits on the coloured triangle, out of the tab order."""
    tab = ' tabindex="-1"' if copy else ""
    links = [
        ("Source on GitHub", REPO),
        ("The data", f"{REPO}/tree/main/data"),
        ("Bezel Charts", "https://github.com/ShazMoghaddam/bezel-charts"),
        ("World Map", "https://github.com/ShazMoghaddam/world-map"),
        ("Website", WEBSITE),
        ("LinkedIn", LINKEDIN),
    ]
    items = " ".join(f'<a href="{url}"{tab}>{name}</a>' for name, url in links)
    return (
        '<div class="wrap foot__in">'
        "<p>© 2026 Shaz Moghaddam · London</p>"
        "<p>Data: Wikidata and MusicBrainz (CC0)</p>"
        f'<p class="foot__links">{items}</p>'
        "</div>"
    )


def stat(big: str, label: str, colour: str) -> str:
    return (
        f'<li class="stat" style="--c:{colour}"><span class="big">{escape(big)}</span>'
        f"<span>{escape(label)}</span></li>"
    )


# The README's charts block ------------------------------------------------------------


def markdown(html_text: str) -> str:
    """A takeaway as Markdown: bold stays bold, every other tag goes."""
    text = re.sub(r"</?strong>", "**", html_text)
    return unescape(re.sub(r"<[^>]+>", "", text))


def readme_charts(section_html: str) -> str:
    """The section's charts for the README, light or dark to match GitHub's theme. Two
    half-width charts sit side by side, with their takeaways in a list underneath."""
    cards = re.findall(
        r'<figure class="([^"]+)">.*?srcset="charts/([a-z-]+)-dark\.svg".*?alt="([^"]*)".*?'
        r"<figcaption>(.*?)</figcaption>",
        section_html,
    )
    out, row = [], []

    def flush():
        if row:
            pics = "\n".join(pic for pic, _ in row)
            notes = "\n".join(f"- {note}" for _, note in row)
            out.append(f"<p>\n{pics}\n</p>\n\n{notes}\n")
            row.clear()

    for cls, name, alt, caption in cards:
        width = charts.WIDE if "card--wide" in cls else charts.HALF
        pic = (
            "<picture>"
            f'<source media="(prefers-color-scheme: dark)" srcset="charts/{name}-dark.svg">'
            f'<img src="charts/{name}-light.svg" alt="{alt}" width="{width}">'
            "</picture>"
        )
        row.append((pic, markdown(caption)))
        if width == charts.WIDE or len(row) == 2:
            flush()
    flush()
    return "\n".join(out)


def readme_block(f: dict, sections: dict[str, str]) -> str:
    findings = "\n".join(f"- **{big}** {label}" for big, label, _ in headlines(f))
    parts = [
        MARKERS[0],
        "## Headline findings\n",
        findings + "\n",
    ]
    for title, html_text in sections.items():
        parts.append(f"## {title}\n")
        parts.append(readme_charts(html_text))
    parts.append(MARKERS[1])
    return "\n".join(parts)


def update_readme(f: dict, sections: dict[str, str]) -> None:
    text = README.read_text(encoding="utf-8")
    start, end = text.index(MARKERS[0]), text.index(MARKERS[1]) + len(MARKERS[1])
    README.write_text(text[:start] + readme_block(f, sections) + text[end:], encoding="utf-8")


def build(alts: dict[str, str]) -> None:
    """Write docs/. alts: {chart name: alt text}, from charts.build_all()."""
    import json

    f = facts()
    DOCS.mkdir(exist_ok=True)
    out = DOCS / "charts"
    if out.exists():
        shutil.rmtree(out)
    # Only the SVGs: the data snapshots (.spec.json) are for CI, not the site.
    shutil.copytree(charts.CHARTS, out, ignore=shutil.ignore_patterns("*.spec.json"))
    (DOCS / ".nojekyll").write_text("")

    counts = (
        f"{plus(f['n_films'])} films, {plus(f['n_books'])} books and {plus(f['n_songs'])} songs"
    )
    description = (
        f"{counts} from Shaz Moghaddam's diary and playlists, turned into data and charts: "
        "decades, true stories, actors, themes, genres, collaborations and where it all comes from."
    )
    sections = {
        "Films": films_section(f, alts),
        "Books": books_section(f, alts),
        "Music": music_section(f, alts),
        "Across all three": across_section(f, alts),
    }
    page = TEMPLATE.read_text(encoding="utf-8").format(
        description=escape(description),
        site=SITE,
        repo=REPO,
        website=WEBSITE,
        linkedin=LINKEDIN,
        world_map=WORLD_MAP,
        n_films=plus(f["n_films"]),
        n_books=plus(f["n_books"]),
        n_songs=plus(f["n_songs"]),
        stats="".join(stat(*s) for s in headlines(f)),
        films=sections["Films"],
        books=sections["Books"],
        music=sections["Music"],
        across=sections["Across all three"],
        map_message=escape(json.dumps(map_message(f), sort_keys=True)),
        map_list=map_list(f),
        pairings=pairings(f),
        film_rows=film_rows(f["films"]),
        book_rows=book_rows(f["books"]),
        song_rows=song_rows(f["music"]),
        footer=footer(),
        footer_copy=footer(copy=True),
        film_count=f["n_films"],
        book_count=f["n_books"],
        song_count=f["n_songs"],
    )
    (DOCS / "index.html").write_text(page, encoding="utf-8")
    update_readme(f, sections)
