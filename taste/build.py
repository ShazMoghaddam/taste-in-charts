"""Join the sources and the hand fixes into the clean tables the report reads.

    films.csv   one row per film
    books.csv   one row per book
    music.csv   one row per song
    artists.csv one row per music artist (country, kind, genres)

Order of trust, highest first: data/overrides.yaml (hand-checked, with a
source), then Wikidata, then MusicBrainz. Every row says where its year came
from, so a chart can be traced back to a source.
"""

from __future__ import annotations

import re

import pandas as pd
import yaml

from . import music, works
from . import musicbrainz as mb
from .config import DATA, LISTS, PROCESSED
from .http import Fetcher
from .match import list_key, read, split_names


def overrides(kind: str) -> dict[str, dict]:
    data = yaml.safe_load((DATA / "overrides.yaml").read_text(encoding="utf-8")) or {}
    return data.get(kind) or {}


def apply(table: pd.DataFrame, kind: str, keys: list[str]) -> pd.DataFrame:
    """Write each override's fields into its row and record its source."""
    table = table.copy()
    table["override_source"] = ""
    rows = {k: i for i, k in enumerate(keys)}
    for key, fields in overrides(kind).items():
        if key not in rows:
            raise ValueError(f"overrides.yaml names a {kind} title that isn't on the list: {key}")
        if not fields.get("source"):
            raise ValueError(f"overrides.yaml entry {key!r} has no source")
        i = table.index[rows[key]]
        for field, value in fields.items():
            column = "override_source" if field == "source" else field
            if column not in table.columns:
                table[column] = ""
            table[column] = table[column].astype(object)
            table.at[i, column] = value
    return table


def descriptions(kind: str) -> dict[str, dict]:
    data = yaml.safe_load((DATA / "descriptions.yaml").read_text(encoding="utf-8")) or {}
    return data.get(kind) or {}


def films(f: Fetcher) -> pd.DataFrame:
    table = works.films(f)
    table["year_source"] = "wikidata"
    stories = works.true_stories(f, table["wikidata"].tolist())
    table["true_story"] = table["wikidata"].isin(stories.keys())
    table["true_story_basis"] = table["wikidata"].map(stories).fillna("")
    table["description"] = table["title"].map(lambda t: descriptions("films")[t]["description"])
    table = apply(table, "films", table["title"].tolist())
    table.loc[
        table["override_source"].str.contains("wikipedia")
        & table["true_story"].eq(True)
        & table["true_story_basis"].eq(""),
        "true_story_basis",
    ] = "based on real events"
    for key, fields in overrides("films").items():
        if "year" in fields:
            table.loc[table["title"] == key, "year_source"] = "override"
    return table


def is_fiction(genres: str) -> bool:
    """'novel' or 'fiction', but not 'non-fiction'."""
    g = genres.lower()
    return "novel" in g or bool(re.search(r"(?<!non-)(?<!non)fiction", g))


def books(f: Fetcher) -> pd.DataFrame:
    table = works.books(f).fillna("")
    genres = table.get("genres", pd.Series("", index=table.index)).str.lower()
    table["kind"] = ["fiction" if is_fiction(g) else "non-fiction" for g in genres]
    # The original language: Wikidata lists translations' languages too.
    table["language"] = table["language"].map(lambda v: str(v).split("; ")[0])
    table["description"] = table["title"].map(lambda t: descriptions("books")[t]["description"])
    table["theme"] = table["title"].map(lambda t: descriptions("books")[t]["theme"])
    table = apply(table, "books", table["title"].tolist())
    return table


def songs(f: Fetcher, mbf: Fetcher) -> tuple[pd.DataFrame, pd.DataFrame]:
    items = pd.read_csv(LISTS / "music.csv", dtype=str, keep_default_na=False)
    matches = read("music")
    facts = music.song_facts(mbf)
    wd_facts = music.wikidata_song_facts(f, [q for q in matches["qid"] if q])

    mbids = [c["mbid"] for cs in facts["mb_credits"] for c in cs]
    artists = music.artist_facts(mbf, mbids)
    by_mbid = artists.set_index("mbid")
    # Where the artist comes from: Wikidata's citizenship or country of origin
    # (MusicBrainz's "country" is often where an artist is based instead).
    named = works.names(f, [q for q in artists["wikidata"] if q])
    countries = {q: v["countries"] for q, v in named.items()}
    artists["countries"] = ["; ".join(countries.get(q, [])) for q in artists["wikidata"]]

    rows = []
    for (_, item), (_, m), (_, s) in zip(
        items.iterrows(), matches.iterrows(), facts.iterrows(), strict=True
    ):
        listed = split_names(item["artists"])
        credited = [CREDIT_ALIASES.get(c["name"], c["name"]) for c in s["mb_credits"]]
        featured = list(
            dict.fromkeys(n for n in listed[1:] + credited[1:] if n.lower() != listed[0].lower())
        )
        w = wd_facts.get(m["qid"], {}) if m["qid"] else {}
        mb_year = int(s["mb_first_release"][:4]) if s["mb_first_release"][:4].isdigit() else None
        # Wikidata's date is for the song itself; MusicBrainz's earliest release
        # can be a demo or a mislabelled bootleg, so it only fills the gaps.
        if w.get("year"):
            year, year_source = w["year"], "wikidata"
        elif mb_year:
            year, year_source = mb_year, "musicbrainz"
        else:
            year, year_source = "", ""
        main = s["mb_credits"][0]["mbid"] if s["mb_credits"] else ""
        a = by_mbid.loc[main] if main in by_mbid.index else None
        rows.append(
            {
                "title": item["title"],
                "artist": listed[0],
                "featured": "; ".join(featured),
                "collaboration": bool(featured),
                "playlist": item["playlist"],
                "year": year,
                "year_source": year_source,
                "language": language(w.get("languages", []), item["playlist"]),
                "genres": "; ".join(w.get("genres", []))
                or (a["mb_genres"] if a is not None else ""),
                "artist_country": artist_country(a, countries),
                "awards": "; ".join(w.get("awards", [])),
                "wikidata": m["qid"],
                "musicbrainz": f"https://musicbrainz.org/recording/{s['mb_recording']}"
                if s["mb_recording"]
                else "",
            }
        )
    table = pd.DataFrame(rows)
    table["genre_family"] = [
        genre_family(g, lang) for g, lang in zip(table["genres"], table["language"], strict=True)
    ]
    keys = [list_key("music", r) for _, r in items.iterrows()]
    table = apply(table, "music", keys)
    table = shaz_knowledge(table, keys)
    return table, artists


def shaz_knowledge(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Fill what no source has from Shaz's own knowledge, marked as such.

    - artist_genres: the genre family of artists neither source covers.
    - decade_estimates: a rough release decade for undated songs. Only the
      decade is filled; the exact year stays unknown. Where a MusicBrainz year
      falls in a different decade, it's a later reissue (streaming uploads of
      older Persian songs are common), so that year is dropped.
    """
    data = yaml.safe_load((DATA / "overrides.yaml").read_text(encoding="utf-8")) or {}
    table = table.copy()
    for artist, family in (data.get("artist_genres") or {}).items():
        table.loc[table["artist"] == artist, "genre_family"] = family
    # A song with no genre takes its artist's usual family from their other
    # songs on the list (Ebi's Derakht from his other Persian pop songs).
    known = table[table["genre_family"].ne("")].groupby("artist")["genre_family"]
    usual = known.agg(lambda g: g.value_counts().index[0])
    missing = table["genre_family"].eq("") & table["artist"].isin(usual.index)
    table.loc[missing, "genre_family"] = table.loc[missing, "artist"].map(usual)

    year = pd.to_numeric(table["year"], errors="coerce")
    table["decade"] = [f"{int(y) // 10 * 10}s" if pd.notna(y) else "" for y in year]
    table["decade_source"] = ["year" if pd.notna(y) else "" for y in year]
    rows = {k: i for i, k in enumerate(keys)}
    for key, decade in (data.get("decade_estimates") or {}).items():
        if key not in rows:
            raise ValueError(f"decade_estimates names a song that isn't on the list: {key}")
        i = table.index[rows[key]]
        if table.at[i, "decade"] and table.at[i, "decade"] != decade:
            if table.at[i, "year_source"] != "musicbrainz":
                raise ValueError(f"{key}: estimate {decade} disagrees with {table.at[i, 'year']}")
            table.at[i, "year"], table.at[i, "year_source"] = "", ""
        if table.at[i, "decade_source"] != "year" or not table.at[i, "year"]:
            table.at[i, "decade"], table.at[i, "decade_source"] = decade, "estimate"
    return table


CREDIT_ALIASES = {
    # MusicBrainz credits some songs under an artist's newer name. Use the name
    # on Spotify, so one artist isn't counted twice.
    "Ye": "Kanye West",
}

LANGUAGE_NAMES = {"African-American English": "English"}


def language(found: list[str], playlist: str) -> str:
    """The song's main language: Wikidata's first, else the playlist's usual one."""
    if found:
        return LANGUAGE_NAMES.get(found[0], found[0])
    return "Persian" if playlist == "Irani" else "English"


def artist_country(a, countries: dict[str, list[str]]) -> str:
    if a is None:
        return ""
    if a["wikidata"] and countries.get(a["wikidata"]):
        return countries[a["wikidata"]][0]
    return a["area"] if a["country"] else ""


# Broad families for the charts, checked in this order against every genre a
# song or its artist has. The first family that matches wins.
GENRE_FAMILIES = [
    ("Persian pop", ("persian",)),
    ("Hip-hop", ("hip hop", "hip-hop", "rap", "trap", "drill", "g-funk", "horrorcore")),
    ("R&B and soul", ("r&b", "rhythm and blues", "soul", "funk", "quiet storm")),
    ("Rock", ("rock", "metal", "punk", "grunge", "indie", "new wave", "britpop")),
    (
        "Electronic and dance",
        (
            "electro",
            "house",
            "dance",
            "edm",
            "techno",
            "trance",
            "disco",
            "eurodance",
            "trip hop",
            "downtempo",
            "acid jazz",
            "synth",
        ),
    ),
    ("Reggae and dancehall", ("reggae", "dancehall")),
    ("Folk and country", ("folk", "country", "americana", "singer-songwriter")),
    ("Jazz and blues", ("jazz", "blues", "bossa nova")),
    ("Latin and world", ("samba", "flamenco", "arabesk", "latin", "reggaeton")),
    ("Pop", ("pop", "ballad")),
]


def genre_family(genres: str, lang: str) -> str:
    """A broad family, or '' when nothing is known (it's never guessed)."""
    text = genres.lower()
    for family, words in GENRE_FAMILIES:
        if any(w in text for w in words):
            if family == "Hip-hop" and lang == "Persian":
                return "Persian hip-hop"
            return family
    return "Other" if text else ""


def build_all() -> dict[str, pd.DataFrame]:
    f = Fetcher(min_interval=0.5)
    mbf = mb.fetcher()
    music_table, artists = songs(f, mbf)
    tables = {"films": films(f), "books": books(f), "music": music_table, "artists": artists}
    PROCESSED.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(PROCESSED / f"{name}.csv", index=False)
    return tables
