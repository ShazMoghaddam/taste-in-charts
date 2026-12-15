"""Build the clean tables in data/processed/ from the sources and the hand fixes.

    python data/build.py

Reads the matches in data/ids/ (run data/match.py first), downloads the facts
from Wikidata and MusicBrainz (saved in data/cache/, so later runs are quick and
work offline), applies data/overrides.yaml and writes films.csv, books.csv,
music.csv and artists.csv. MusicBrainz allows about one request a second, so
the first run takes around ten minutes.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from taste import build  # noqa: E402


def main() -> None:
    for name, table in build.build_all().items():
        print(f"{name}: {len(table)} rows")


if __name__ == "__main__":
    main()
