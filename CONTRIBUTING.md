# Contributing

Thanks for your interest. This is a personal project, so the lists themselves aren't open to changes, but corrections to the facts are very welcome.

## Getting set up

```bash
pip install -e ".[dev]"
python -m taste.report   # works offline, from data/processed
```

Rebuilding the data from the sources (`data/match.py`, then `data/build.py`) needs a network connection. Answers are cached in `data/cache/`, which is git-ignored.

## Before you open a pull request

```bash
ruff check .
ruff format .
pytest
python -m taste.report
```

CI runs the same checks and fails if the committed charts, report page or README block don't match the data, so commit what `python -m taste.report` writes.

## Fact corrections

If a year, director, actor, country or credit looks wrong, please open an issue with the title, the value you expected and a source. Fixes go in `data/overrides.yaml`, and every entry there needs a `source` link. Fixing the fact on Wikidata or MusicBrainz too helps everyone.

## Style

- Plain, clear names and short docstrings that explain why, not just what.
- Every number on the page is worked out from the data in code. Don't type figures into the template.
