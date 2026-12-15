"""Draw every chart and build the report page.

    python -m taste.report

Works offline from the committed tables in data/processed/, so CI can check
that charts/ and docs/ match the data. Run it after data/build.py.
"""

from __future__ import annotations

from . import charts, site


def main() -> None:
    alts = charts.build_all()
    site.build(alts)
    print(f"{len(alts)} charts in charts/, page in docs/index.html")


if __name__ == "__main__":
    main()
