"""Match every title on the lists to its Wikidata ID.

    python data/match.py                 # all three lists
    python data/match.py --only music    # one list
    python data/match.py --refresh       # ask Wikidata again instead of using the cache

Writes data/ids/<kind>.csv (the IDs) and data/review/matches.md (a table to
check by eye). Hand decisions go in data/pins.yaml.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from taste import match  # noqa: E402
from taste.config import KINDS, REVIEW  # noqa: E402
from taste.http import Fetcher  # noqa: E402

COLUMNS = {
    "films": ["title", "year", "wikidata_label", "wikidata_year", "wikidata_people"],
    "books": ["title", "author", "wikidata_label", "wikidata_year", "wikidata_people"],
    "music": ["title", "artists", "wikidata_label", "wikidata_year", "wikidata_people"],
}
ORDER = {"check": 0, "none": 1, "pinned": 2, "sure": 3}


def review_table(kind: str, table: pd.DataFrame) -> str:
    """Markdown: counts, then the rows that need a look first, each linked to Wikidata."""
    counts = table["confidence"].value_counts()
    summary = ", ".join(f"{counts.get(c, 0)} {c}" for c in ("sure", "pinned", "check", "none"))
    lines = [f"## {kind.title()} ({len(table)}: {summary})", ""]
    cols = COLUMNS[kind]
    lines.append("| " + " | ".join(["", *cols, "Wikidata"]) + " |")
    lines.append("|" + "---|" * (len(cols) + 2))
    rows = table.assign(_o=table["confidence"].map(ORDER)).sort_values("_o", kind="stable")
    for _, r in rows.iterrows():
        link = f"[{r['qid']}](https://www.wikidata.org/wiki/{r['qid']})" if r["qid"] else ""
        cells = [str(r[c]).replace("|", "/") for c in cols]
        lines.append("| " + " | ".join([r["confidence"], *cells, link]) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="+", choices=KINDS, default=list(KINDS))
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    fetcher = Fetcher(refresh=args.refresh)
    sections = []
    for kind in KINDS:
        if kind in args.only:
            table = match.match(fetcher, kind)
            match.write(kind, table)
        else:
            table = match.read(kind)
        counts = table["confidence"].value_counts().to_dict()
        print(f"{kind}: {counts}")
        sections.append(review_table(kind, table))

    REVIEW.mkdir(parents=True, exist_ok=True)
    intro = (
        "# Wikidata matches\n\n"
        "Built by `python data/match.py`. **sure**: right kind of thing, and the title and "
        "the year, author or artist agree. **pinned**: chosen by hand in `data/pins.yaml`. "
        "**check**: a likely match where something didn't line up. **none**: not found on "
        "Wikidata, so its facts will come from `data/overrides.yaml`.\n\n"
    )
    (REVIEW / "matches.md").write_text(intro + "\n".join(sections), encoding="utf-8")


if __name__ == "__main__":
    main()
