"""Small helpers for the two Wikidata endpoints we use.

- search_many(): find candidate IDs for many titles in one request. It runs
  Wikidata's search through the query service (the MWAPI service), because the
  main site's API limits shared cloud addresses much harder than the query
  service does.
- sparql(): the query service, to read facts about a set of IDs at once.
"""

from __future__ import annotations

from collections.abc import Iterable

import requests

from .http import Fetcher

API = "https://www.wikidata.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"


def search_many(
    fetcher: Fetcher, terms: list[str], type_filter: str | None, limit: int = 10
) -> dict[str, list[dict]]:
    """Candidates for each term, best first: {term: [{id, label, description}]}.

    Two searches are combined. The entity search matches labels and aliases (the
    same as the search box). The full-text search only returns items of the right
    kind (type_filter, e.g. 'P31=Q11424|P31=Q506240'), which rescues common
    titles like "Hello" that the entity search buries under other things.
    Pass type_filter=None to skip the full-text search.
    """
    results: dict[str, list[dict]] = {t: [] for t in terms}
    for batch in chunks(sorted(set(terms)), 20):
        listed = " ".join('"' + t.replace("\\", "").replace('"', '\\"') + '"' for t in batch)
        entity = f"""
        SELECT ?term ?item ?ordinal ?itemLabel ?itemDescription WHERE {{
          VALUES ?term {{ {listed} }}
          SERVICE wikibase:mwapi {{
            bd:serviceParam wikibase:endpoint "www.wikidata.org";
                            wikibase:api "EntitySearch";
                            mwapi:search ?term; mwapi:language "en"; mwapi:limit "{limit}".
            ?item wikibase:apiOutputItem mwapi:item.
            ?ordinal wikibase:apiOrdinal true.
          }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fa,es,fr,pt". }}
        }}"""
        typed = f"""
        SELECT ?term ?item ?ordinal ?itemLabel ?itemDescription WHERE {{
          VALUES ?term {{ {listed} }}
          BIND(CONCAT(?term, " haswbstatement:{type_filter}") AS ?text)
          SERVICE wikibase:mwapi {{
            bd:serviceParam wikibase:endpoint "www.wikidata.org";
                            wikibase:api "Search";
                            mwapi:srsearch ?text; mwapi:srlimit "{limit}".
            ?item wikibase:apiOutputItem mwapi:title.
            ?ordinal wikibase:apiOrdinal true.
          }}
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fa,es,fr,pt". }}
        }}"""
        rows = []
        if type_filter:
            rows += [
                {**r, "how": "typed"} for r in _safe_sparql(fetcher, typed, batch, type_filter)
            ]
        rows += [{**r, "how": "entity"} for r in sparql(fetcher, entity)]
        seen: dict[str, set[str]] = {t: set() for t in batch}
        # Typed results first (right kind of thing), then the entity search, each in rank order.
        rows.sort(key=lambda r: (r["term"], r["how"] != "typed", int(r.get("ordinal", 0))))
        for row in rows:
            term, item = row["term"], qid(row["item"])
            if term not in seen or item in seen[term] or not item.startswith("Q"):
                continue
            seen[term].add(item)
            results[term].append(
                {
                    "id": item,
                    "label": row.get("itemLabel", ""),
                    "description": row.get("itemDescription", ""),
                }
            )
    return results


def _safe_sparql(fetcher: Fetcher, query: str, batch: list[str], type_filter: str) -> list[dict]:
    """The full-text search fails for a whole batch if one title trips it up.

    When that happens, search the titles one by one and skip any title that still
    fails; the entity search still covers it.
    """
    try:
        return sparql(fetcher, query)
    except requests.HTTPError:
        if len(batch) == 1:
            return []
    rows = []
    for term in batch:
        rows += search_many_typed_one(fetcher, term, type_filter)
    return rows


def search_many_typed_one(fetcher: Fetcher, term: str, type_filter: str) -> list[dict]:
    safe = term.replace("\\", "").replace('"', '\\"')
    query = f"""
    SELECT ?term ?item ?ordinal ?itemLabel ?itemDescription WHERE {{
      VALUES ?term {{ "{safe}" }}
      BIND(CONCAT(?term, " haswbstatement:{type_filter}") AS ?text)
      SERVICE wikibase:mwapi {{
        bd:serviceParam wikibase:endpoint "www.wikidata.org";
                        wikibase:api "Search";
                        mwapi:srsearch ?text; mwapi:srlimit "10".
        ?item wikibase:apiOutputItem mwapi:title.
        ?ordinal wikibase:apiOrdinal true.
      }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,mul,fa,es,fr,pt". }}
    }}"""
    try:
        return sparql(fetcher, query)
    except requests.HTTPError:
        return []


def sparql(fetcher: Fetcher, query: str) -> list[dict]:
    """Rows of a SELECT query, each a dict of variable to plain string value."""
    data = fetcher.get_json(SPARQL, {"query": query, "format": "json"})
    rows = []
    for binding in data["results"]["bindings"]:
        rows.append({k: v["value"] for k, v in binding.items()})
    return rows


def qid(uri: str) -> str:
    """'http://www.wikidata.org/entity/Q42' -> 'Q42'."""
    return uri.rsplit("/", 1)[-1]


def values(ids: Iterable[str]) -> str:
    """A SPARQL VALUES list: 'wd:Q1 wd:Q2'."""
    return " ".join(f"wd:{i}" for i in ids)


def chunks(items: list, size: int) -> Iterable[list]:
    for start in range(0, len(items), size):
        yield items[start : start + size]
