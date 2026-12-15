"""Facts about each film and book from Wikidata.

Each matched item is downloaded whole (Special:EntityData), because the whole
item keeps statements in the order editors entered them. For cast lists that is
billing order, so the first three are the leads. The IDs the items point to
(people, countries, genres, awards) are then named in one batch.
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from . import wikidata as wd
from .http import Fetcher
from .match import read

ENTITY = "https://www.wikidata.org/wiki/Special:EntityData/{}.json"


def entity(f: Fetcher, qid: str) -> dict:
    data = f.get_json(ENTITY.format(qid), {})
    return next(iter(data["entities"].values()))


def ids(item: dict, prop: str) -> list[str]:
    """The item IDs a property points to, in the order they were entered (no duplicates)."""
    out = []
    for claim in item.get("claims", {}).get(prop, []):
        value = claim["mainsnak"].get("datavalue", {}).get("value")
        if (
            isinstance(value, dict)
            and value.get("id", "").startswith("Q")
            and value["id"] not in out
        ):
            if claim.get("rank") != "deprecated":
                out.append(value["id"])
    return out


def earliest_year(item: dict, *props: str) -> int | None:
    years = []
    for prop in props:
        for claim in item.get("claims", {}).get(prop, []):
            time = claim["mainsnak"].get("datavalue", {}).get("value", {}).get("time", "")
            if len(time) > 5 and time[1:5].isdigit():
                years.append(int(time[1:5]))
    return min(years) if years else None


def minutes(item: dict) -> int | None:
    for claim in item.get("claims", {}).get("P2047", []):
        value = claim["mainsnak"].get("datavalue", {}).get("value", {})
        if value.get("unit", "").endswith("Q7727"):  # minute
            return round(float(value["amount"]))
    return None


def wikipedia(item: dict) -> str:
    title = item.get("sitelinks", {}).get("enwiki", {}).get("title")
    return f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}" if title else ""


def names(f: Fetcher, qids: Iterable[str]) -> dict[str, dict]:
    """{QID: {label, countries}} for people, countries, genres and awards, in batches.

    countries are a person's citizenship (P27), or a group's country of origin
    (P495), so authors, directors and artists can go on the world map.
    """
    qids = sorted(set(qids))
    out: dict[str, dict] = {q: {"label": "", "countries": []} for q in qids}
    for batch in wd.chunks(qids, 200):
        query = f"""
        SELECT ?item ?itemLabel ?countryLabel WHERE {{
          VALUES ?item {{ {wd.values(batch)} }}
          OPTIONAL {{ ?item wdt:P27|wdt:P495 ?country . }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fa". }}
        }}"""
        for row in wd.sparql(f, query):
            entry = out[wd.qid(row["item"])]
            entry["label"] = row.get("itemLabel", "")
            country = row.get("countryLabel")
            if country and country not in entry["countries"]:
                entry["countries"].append(country)
    return out


def joined(values: Iterable[str]) -> str:
    return "; ".join(v for v in values if v)


def films(f: Fetcher) -> pd.DataFrame:
    matches = read("films")
    items = {q: entity(f, q) for q in matches["qid"] if q}
    wanted = set()
    for item in items.values():
        for prop in ("P57", "P161", "P495", "P364", "P136", "P166", "P1411"):
            wanted.update(ids(item, prop)[:3] if prop == "P161" else ids(item, prop))
    named = names(f, wanted)

    def label(q):
        return named[q]["label"]

    rows = []
    for _, m in matches.iterrows():
        item = items[m["qid"]]
        directors = ids(item, "P57")
        awards = [label(q) for q in ids(item, "P166")]
        nominations = [label(q) for q in ids(item, "P1411")]
        rows.append(
            {
                "title": m["title"],
                "year": earliest_year(item, "P577") or m["year"],
                "directors": joined(label(q) for q in directors),
                "director_countries": joined(
                    dict.fromkeys(c for q in directors for c in named[q]["countries"])
                ),
                # The cast list is in the order editors entered it, which is
                # nearly always billing order. The few films where it isn't are
                # fixed in data/overrides.yaml.
                "lead_actors": joined(label(q) for q in ids(item, "P161")[:3]),
                "countries": joined(label(q) for q in ids(item, "P495")),
                "languages": joined(label(q) for q in ids(item, "P364")),
                "genres": joined(label(q) for q in ids(item, "P136")),
                "runtime_min": minutes(item) or "",
                "oscars_won": sum("Academy Award" in a for a in awards),
                "oscar_nominations": sum("Academy Award" in a for a in nominations),
                "awards": joined(awards),
                "wikidata": m["qid"],
                "wikipedia": wikipedia(item),
            }
        )
    return pd.DataFrame(rows)


def books(f: Fetcher) -> pd.DataFrame:
    matches = read("books")
    items = {q: entity(f, q) for q in matches["qid"] if q}
    wanted = set()
    for item in items.values():
        for prop in ("P50", "P136", "P921", "P407", "P166"):
            wanted.update(ids(item, prop))
    named = names(f, wanted)

    def label(q):
        return named[q]["label"]

    rows = []
    for _, m in matches.iterrows():
        item = items.get(m["qid"])
        if item is None:
            rows.append({"title": m["title"], "author": m["author"], "wikidata": ""})
            continue
        authors = ids(item, "P50")
        rows.append(
            {
                "title": m["title"],
                "author": joined(label(q) for q in authors) or m["author"],
                "author_countries": joined(
                    dict.fromkeys(c for q in authors for c in named[q]["countries"])
                ),
                "year": earliest_year(item, "P577", "P571") or "",
                "genres": joined(label(q) for q in ids(item, "P136")),
                "subjects": joined(label(q) for q in ids(item, "P921")),
                "language": joined(label(q) for q in ids(item, "P407")),
                "awards": joined(label(q) for q in ids(item, "P166")),
                "wikidata": m["qid"],
                "wikipedia": wikipedia(item),
            }
        )
    return pd.DataFrame(rows)


def true_stories(f: Fetcher, qids: list[str]) -> dict[str, str]:
    """{QID: why it counts as a true story} for films Wikidata ties to real events.

    A film counts if Wikidata calls it a biographical film or a docudrama, or
    if its main subject is a real person. "Historical film" alone doesn't
    count: Titanic is set during a real event, but its story is invented.
    """
    query = f"""
    SELECT ?item ?genreLabel ?subjectLabel WHERE {{
      VALUES ?item {{ {wd.values(qids)} }}
      {{ ?item wdt:P136 ?genre . VALUES ?genre {{ wd:Q645928 wd:Q622370 }} }}
      UNION
      {{ ?item wdt:P921 ?subject . ?subject wdt:P31 wd:Q5 . }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}"""
    out: dict[str, str] = {}
    for row in wd.sparql(f, query):
        q = wd.qid(row["item"])
        reason = row.get("genreLabel") or f"about {row.get('subjectLabel', 'a real person')}"
        out.setdefault(q, reason)
    return out
