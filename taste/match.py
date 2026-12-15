"""Find the Wikidata ID for every title on the lists.

For each title we ask the search box for up to 10 candidates, read a few facts
about all of them in one go (what kind of thing it is, its year, and its
director, author or performer), then score them against what we already know
from the list: the year for a film, the author for a book, the artist for a song.

The result is a confidence for each match:
- "sure":  right kind of thing, and the year, author or artist agrees
- "check": a likely match, but something didn't line up, so look at it by eye
- "none":  nothing suitable on Wikidata; the facts come from overrides instead

Hand decisions live in data/pins.yaml and always win: a pinned ID is used as
it is (confidence "pinned"), and a title pinned to null is marked "none" (not on
Wikidata). Matches are written to data/ids/<kind>.csv. Once every row there is
"sure" or "pinned", later runs never drift to a different film or song with
the same name.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

import pandas as pd
import yaml

from . import wikidata as wd
from .config import DATA, IDS, LISTS
from .http import Fetcher

# What kind of item each list wants (Wikidata "instance of", P31).
FILM_TYPES = {
    "Q11424",  # film
    "Q506240",  # television film
    "Q24862",  # short film
    "Q202866",  # animated film
    "Q17123180",  # sequel film
    "Q229390",  # 3D film
}
BOOK_TYPES = {
    "Q7725634",  # literary work
    "Q571",  # book
    "Q47461344",  # written work
    "Q8261",  # novel
    "Q3331189",  # version, edition or translation
    "Q1279564",  # short story collection
    "Q35760",  # essay
}
SONG_TYPES = {
    "Q7366",  # song
    "Q134556",  # single
    "Q105543609",  # musical work/composition
    "Q2188189",  # musical work
    "Q55850593",  # music track with vocals
    "Q7302866",  # audio track
}

# The full-text search only returns items of these kinds (Wikidata's search syntax).
TYPE_FILTERS = {
    "films": "P31=Q11424|P31=Q506240",
    "books": "P31=Q7725634|P31=Q571|P31=Q47461344|P31=Q8261",
    "music": "P31=Q7366|P31=Q134556|P31=Q105543609",
}

KIND_SETTINGS = {
    # kind: (accepted types, people property, words in a description that hint at the kind)
    "films": (FILM_TYPES, "P57", ("film", "movie")),
    "books": (BOOK_TYPES, "P50", ("book", "novel", "essay", "written", "nonfiction", "memoir")),
    "music": (SONG_TYPES, "P175", ("song", "single", "track")),
}


@dataclass
class Candidate:
    qid: str
    label: str
    description: str
    rank: int
    types: set[str]
    year: int | None
    people: list[str]


def fold(text: str) -> str:
    """Lowercase, no accents, letters and digits only: 'Beyoncé!' -> 'beyonce'."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def clean_title(title: str) -> str:
    """Drop the bits Spotify adds that Wikidata won't have: '(feat. X)', '- 2011 Remaster'."""
    title = re.sub(r"\s*\((feat|with)\.? [^)]*\)", "", title, flags=re.I)
    title = re.sub(
        r"\s*-\s*(\d{4} )?(remaster(ed)?|radio edit|single version|remix).*$", "", title, flags=re.I
    )
    return title.strip()


def split_names(names: str) -> list[str]:
    return [n.strip() for n in str(names or "").split(";") if n.strip()]


def people_agree(expected: list[str], found: list[str]) -> bool:
    """True if any expected name shares its surname (or whole name) with any found name."""
    found_folded = [fold(f) for f in found if fold(f)]
    for name in expected:
        key = fold(name)
        if not key:
            continue
        last = key.split()[-1]
        for f in found_folded:
            if key == f or key in f or f in key or (len(last) > 3 and last in f.split()):
                return True
    return False


def fetch_candidates(
    fetcher: Fetcher, kind: str, titles: list[str], typed: bool = True
) -> dict[str, list[Candidate]]:
    """Search each title, then read type, year and people for every candidate at once."""
    type_filter = TYPE_FILTERS[kind] if typed else None
    found = wd.search_many(fetcher, [clean_title(t) for t in titles], type_filter)
    hits: dict[str, list[dict]] = {t: found[clean_title(t)] for t in titles}
    ids = sorted({h["id"] for hs in hits.values() for h in hs})

    described = describe(
        fetcher, kind, ids, labels={h["id"]: h for hs in hits.values() for h in hs}
    )
    out: dict[str, list[Candidate]] = {}
    for title, hs in hits.items():
        out[title] = [
            Candidate(**{**described[h["id"]].__dict__, "rank": rank}) for rank, h in enumerate(hs)
        ]
    return out


def songs_by_artists(fetcher: Fetcher, names: list[str]) -> dict[str, list[Candidate]]:
    """Every song Wikidata credits to each artist name: {folded name: [Candidate]}.

    Searching song titles works badly ("Hello", "Numb", "Roses" each match
    hundreds of things), so for music we go the other way: find the artists,
    then list the songs they perform (P175). Artists are found with the search
    box, which ignores case ("XXXTENTACION" is "XXXTentacion" on Wikidata), and
    the top three results for each name are kept, as the right one is not always
    first. A wrong artist does no harm: their songs won't have the right title.
    """
    names = sorted(set(names))
    found = wd.search_many(fetcher, names, None, limit=3)
    artist_names: dict[str, set[str]] = {}
    for name in names:
        for hit in found[name]:
            artist_names.setdefault(hit["id"], set()).add(fold(name))
    # Short names like "Ebi" are buried in the search results, so also take any
    # item whose name is exactly the artist's name.
    for name, artist in exact_label_items(fetcher, names):
        artist_names.setdefault(artist, set()).add(fold(name))

    out: dict[str, list[Candidate]] = {}
    for batch in wd.chunks(sorted(artist_names), 60):
        query = f"""
        SELECT ?artist ?artistLabel ?work ?workLabel ?workDescription (MIN(?d) AS ?date) WHERE {{
          VALUES ?artist {{ {wd.values(batch)} }}
          ?work wdt:P175 ?artist ; wdt:P31 ?type .
          VALUES ?type {{ {wd.values(sorted(SONG_TYPES))} }}
          OPTIONAL {{ ?work wdt:P577 ?d . }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fa,es,fr,pt". }}
        }} GROUP BY ?artist ?artistLabel ?work ?workLabel ?workDescription"""
        for row in wd.sparql(fetcher, query):
            year = row.get("date", "")[:4]
            cand = Candidate(
                qid=wd.qid(row["work"]),
                label=row.get("workLabel", ""),
                description=row.get("workDescription", ""),
                rank=0,
                types=set(SONG_TYPES),
                year=int(year) if year.isdigit() else None,
                people=[row.get("artistLabel", "")],
            )
            for name in artist_names[wd.qid(row["artist"])]:
                out.setdefault(name, []).append(cand)
    return out


def exact_label_items(fetcher: Fetcher, names: list[str]) -> list[tuple[str, str]]:
    """(name, QID) for items labelled exactly name that perform at least one song."""
    pairs = []
    for batch in wd.chunks(names, 40):
        listed = " ".join(
            f'"{n}"@{lang}'
            for n in (x.replace('"', '\\"') for x in batch)
            for lang in ("en", "mul")
        )
        query = f"""
        SELECT DISTINCT ?name ?artist WHERE {{
          VALUES ?name {{ {listed} }}
          ?artist rdfs:label ?name .
          FILTER EXISTS {{ ?work wdt:P175 ?artist . }}
        }}"""
        pairs += [(r["name"], wd.qid(r["artist"])) for r in wd.sparql(fetcher, query)]
    return pairs


def describe(
    fetcher: Fetcher, kind: str, ids: list[str], labels: dict[str, dict] | None = None
) -> dict[str, Candidate]:
    """Type, year and people for each ID, read in batches."""
    _, people_prop, _ = KIND_SETTINGS[kind]
    facts: dict[str, dict] = {
        i: {"types": set(), "years": [], "people": set(), "label": "", "description": ""}
        for i in ids
    }
    for batch in wd.chunks(ids, 150):
        query = f"""
        SELECT ?item ?itemLabel ?itemDescription ?type ?date ?personLabel WHERE {{
          VALUES ?item {{ {wd.values(batch)} }}
          OPTIONAL {{ ?item wdt:P31 ?type . }}
          OPTIONAL {{ ?item wdt:P577 ?date . }}
          OPTIONAL {{ ?item wdt:{people_prop} ?person . }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fa,es,fr". }}
        }}"""
        for row in wd.sparql(fetcher, query):
            f = facts[wd.qid(row["item"])]
            f["label"] = row.get("itemLabel", f["label"])
            f["description"] = row.get("itemDescription", f["description"])
            if "type" in row:
                f["types"].add(wd.qid(row["type"]))
            if "date" in row and row["date"][:4].lstrip("-").isdigit():
                f["years"].append(int(row["date"][:4]))
            if "personLabel" in row:
                f["people"].add(row["personLabel"])

    labels = labels or {}
    return {
        i: Candidate(
            qid=i,
            label=labels.get(i, {}).get("label") or f["label"],
            description=labels.get(i, {}).get("description") or f["description"],
            rank=0,
            types=f["types"],
            year=min(f["years"]) if f["years"] else None,
            people=sorted(f["people"]),
        )
        for i, f in facts.items()
    }


def score(kind: str, cand: Candidate, row: pd.Series) -> tuple[float, bool, bool]:
    """(score, right kind of thing, year/author/artist agrees)."""
    types, _, words = KIND_SETTINGS[kind]
    desc = cand.description.lower()
    right_kind = bool(cand.types & types) or any(re.search(rf"\b{w}\b", desc) for w in words)

    exact_year = False
    if kind == "films":
        # Release years differ by a year now and then (festival vs cinema), so
        # allow one year either way, but prefer an exact match.
        agrees = cand.year is not None and abs(cand.year - int(row["year"])) <= 1
        exact_year = cand.year == int(row["year"])
    elif kind == "books":
        agrees = people_agree(split_names(row["author"]), cand.people + [cand.description])
    else:
        agrees = people_agree(split_names(row["artists"]), cand.people + [cand.description])

    title_match = titles_agree(cand.label, row["title"])
    points = 3 * right_kind + 4 * agrees + 1 * exact_year + 3 * title_match + (10 - cand.rank) / 10
    if kind == "music":
        # An artist often has the same song more than once on Wikidata (the single,
        # a live recording, a remaster). The original carries a release date, and
        # is the earliest, so prefer that one.
        if cand.year:
            points += 1 + (2100 - cand.year) / 1000
    return points, right_kind, agrees and title_match


def titles_agree(label: str, title: str) -> bool:
    """The Wikidata label is the title, or starts with it ('Ikigai: The Japanese secret...')."""
    a, b = fold(label), fold(clean_title(title))
    if not a or not b:
        return False
    # Spelling variants we know about: 'Se7en' is 'Seven' on Wikidata.
    a, b = a.replace("se7en", "seven"), b.replace("se7en", "seven")
    # Only the label may be longer: 'Harvest' is not a match for 'Harvest Moon'.
    return a == b or a.startswith(b + " ")


def load_pins(kind: str) -> dict[str, str | None]:
    """{list key: QID, or None for 'not on Wikidata'} from data/pins.yaml."""
    path = DATA / "pins.yaml"
    if not path.exists():
        return {}
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get(kind) or {}


def list_key(kind: str, row: pd.Series) -> str:
    """How a pin names a row: the title, plus the first artist for songs ('Hello | Adele')."""
    if kind == "music":
        return f"{row['title']} | {split_names(row['artists'])[0]}"
    return row["title"]


def match(fetcher: Fetcher, kind: str) -> pd.DataFrame:
    """The best candidate for every title on one list, with a confidence."""
    items = pd.read_csv(LISTS / f"{kind}.csv", dtype=str, keep_default_na=False)
    pins = load_pins(kind)
    if kind == "music":
        by_artist = songs_by_artists(fetcher, [n for a in items["artists"] for n in split_names(a)])
        candidates = {
            r["title"]: [c for n in split_names(r["artists"]) for c in by_artist.get(fold(n), [])]
            for _, r in items.iterrows()
        }
        # Artist names are matched exactly, so "XXXTENTACION" misses "XXXTentacion".
        # Searching the titles as well covers those.
        # The title search also finds the original single when the artist's own
        # list only has a later recording of it.
        titles = items["title"].tolist()
        for title, found in fetch_candidates(fetcher, kind, titles, typed=False).items():
            candidates[title] = candidates[title] + found
    else:
        candidates = fetch_candidates(fetcher, kind, items["title"].tolist())
    pinned_ids = [q for q in pins.values() if q]
    pinned = describe(fetcher, kind, pinned_ids) if pinned_ids else {}

    rows = []
    for _, row in items.iterrows():
        key = list_key(kind, row)
        if key in pins:
            q = pins[key]
            best = pinned.get(q) if q else None
            rows.append(result(row, best, "pinned" if q else "none"))
            continue
        best, best_score, best_flags = None, -1.0, (False, False)
        for cand in candidates[row["title"]]:
            s, right_kind, agrees = score(kind, cand, row)
            if right_kind and titles_agree(cand.label, row["title"]) and s > best_score:
                best, best_score, best_flags = cand, s, (right_kind, agrees)
        if best is None or (kind == "music" and not best_flags[1]):
            # A song with the right title but a different artist is a different
            # song (or the original of a cover), so it's not a match.
            confidence = "none"
            best = None
        elif all(best_flags):
            confidence = "sure"
        else:
            confidence = "check"
        rows.append(result(row, best, confidence))
    unused = set(pins) - {list_key(kind, r) for _, r in items.iterrows()}
    if unused:
        raise ValueError(f"pins.yaml names {kind} that aren't on the list: {sorted(unused)}")
    return pd.DataFrame(rows)


def result(row: pd.Series, best: Candidate | None, confidence: str) -> dict:
    return {
        **row.to_dict(),
        "qid": best.qid if best else "",
        "wikidata_label": best.label if best else "",
        "wikidata_description": best.description if best else "",
        "wikidata_year": best.year if best and best.year else "",
        "wikidata_people": "; ".join(best.people) if best else "",
        "confidence": confidence,
    }


def read(kind: str) -> pd.DataFrame:
    return pd.read_csv(IDS / f"{kind}.csv", dtype=str, keep_default_na=False)


def write(kind: str, table: pd.DataFrame) -> None:
    IDS.mkdir(parents=True, exist_ok=True)
    table.to_csv(IDS / f"{kind}.csv", index=False)
