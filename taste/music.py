"""Facts about each song from MusicBrainz: first release year, credits, artists.

For every song on the list we search MusicBrainz for recordings with the same
title by the same main artist, then keep the earliest release. A song comes out
many times (the single, the album, compilations, remasters), and the earliest
date is when it first came out. For a cover, the main artist is the cover
artist, so this gives the year of the version on the playlist.

Each artist is then looked up once, for their country, genres and Wikidata ID.
"""

from __future__ import annotations

import pandas as pd

from . import musicbrainz as mb
from .config import LISTS
from .http import Fetcher
from .match import clean_title, fold, split_names


def best_recording(recordings: list[dict], title: str, artist: str) -> dict | None:
    """The earliest-released recording whose title and main artist both match."""
    want_title, want_artist = fold(clean_title(title)), fold(artist)
    keep = []
    for rec in recordings:
        names = [
            fold(c.get("name", "")) for c in rec.get("artist-credit", []) if isinstance(c, dict)
        ]
        rec_title = fold(clean_title(rec.get("title", "")))
        title_ok = rec_title == want_title or rec_title.startswith(want_title + " ")
        artist_ok = any(
            want_artist == n or want_artist in n or n in want_artist for n in names if n
        )
        if title_ok and artist_ok and rec.get("first-release-date"):
            keep.append(rec)
    if not keep:
        return None
    return min(keep, key=lambda r: r["first-release-date"])


def credits(rec: dict) -> list[dict]:
    """[{name, mbid, joinphrase}] in credit order: main artist first, then guests."""
    return [
        {
            "name": c.get("name") or c["artist"]["name"],
            "mbid": c["artist"]["id"],
            "join": c.get("joinphrase", ""),
        }
        for c in rec.get("artist-credit", [])
        if isinstance(c, dict) and "artist" in c
    ]


def song_facts(f: Fetcher) -> pd.DataFrame:
    """One row per song: MusicBrainz recording, first release, credits."""
    items = pd.read_csv(LISTS / "music.csv", dtype=str, keep_default_na=False)
    rows = []
    for _, item in items.iterrows():
        main = split_names(item["artists"])[0]
        rec = best_recording(
            mb.search_recordings(f, clean_title(item["title"]), main), item["title"], main
        )
        rows.append(
            {
                "title": item["title"],
                "artists": item["artists"],
                "mb_recording": rec["id"] if rec else "",
                "mb_title": rec["title"] if rec else "",
                "mb_first_release": rec.get("first-release-date", "") if rec else "",
                "mb_credits": credits(rec) if rec else [],
            }
        )
    return pd.DataFrame(rows)


def artist_facts(f: Fetcher, mbids: list[str]) -> pd.DataFrame:
    """One row per artist: country, kind (person or group), genres, Wikidata ID."""
    rows = []
    for mbid in sorted(set(mbids)):
        a = mb.artist(f, mbid)
        genres = sorted(a.get("genres", []), key=lambda g: -g.get("count", 0))
        rows.append(
            {
                "mbid": mbid,
                "name": a.get("name", ""),
                "kind": a.get("type", ""),
                "country": a.get("country", "") or "",
                "area": (a.get("area") or {}).get("name", ""),
                "mb_genres": "; ".join(g["name"] for g in genres[:3]),
                "wikidata": mb.wikidata_id(a),
            }
        )
    return pd.DataFrame(rows)


def wikidata_song_facts(f: Fetcher, qids: list[str]) -> dict[str, dict]:
    """{QID: {year, genres, languages, awards}} for the songs matched on Wikidata."""
    from . import wikidata as wd

    out: dict[str, dict] = {
        q: {"year": None, "genres": [], "languages": [], "awards": []} for q in qids
    }
    for batch in wd.chunks(sorted(set(qids)), 150):
        query = f"""
        SELECT ?item ?date ?genreLabel ?langLabel ?awardLabel WHERE {{
          VALUES ?item {{ {wd.values(batch)} }}
          OPTIONAL {{ ?item wdt:P577 ?date . }}
          OPTIONAL {{ ?item wdt:P136 ?genre . }}
          OPTIONAL {{ ?item wdt:P407 ?lang . }}
          OPTIONAL {{ ?item wdt:P166 ?award . }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul". }}
        }}"""
        for row in wd.sparql(f, query):
            entry = out[wd.qid(row["item"])]
            year = row.get("date", "")[:4]
            if year.isdigit():
                entry["year"] = min(entry["year"] or 9999, int(year))
            for key, col in (
                ("genres", "genreLabel"),
                ("languages", "langLabel"),
                ("awards", "awardLabel"),
            ):
                value = row.get(col)
                if value and value not in entry[key]:
                    entry[key].append(value)
    return out
