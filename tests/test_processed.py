"""Checks on the clean tables in data/processed/. These run offline in CI."""

import pandas as pd
import pytest
import yaml

from taste.config import DATA, LISTS, PROCESSED


def load(name):
    path = PROCESSED / f"{name}.csv"
    if not path.exists():
        pytest.skip(f"{name}.csv not built yet")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


@pytest.mark.parametrize("kind", ["films", "books", "music"])
def test_one_row_per_listed_title_in_list_order(kind):
    listed = pd.read_csv(LISTS / f"{kind}.csv", dtype=str, keep_default_na=False)
    assert load(kind)["title"].tolist() == listed["title"].tolist()


def test_every_film_has_a_year_a_director_and_lead_actors():
    films = load("films")
    assert films["year"].str.fullmatch(r"\d{4}").all()
    assert films["directors"].ne("").all()
    assert films["lead_actors"].ne("").all()


def test_years_are_plausible():
    for kind, low in (("films", 1900), ("books", 1900), ("music", 1950)):
        years = pd.to_numeric(load(kind)["year"], errors="coerce").dropna()
        assert years.between(low, 2026).all(), kind


def test_every_song_year_says_where_it_came_from():
    music = load("music")
    has_year = music["year"] != ""
    assert music.loc[has_year, "year_source"].isin({"wikidata", "musicbrainz", "override"}).all()


def test_collaborations_match_featured_artists():
    music = load("music")
    assert (music["collaboration"] == "True").eq(music["featured"] != "").all()


def test_every_override_has_a_source():
    overrides = yaml.safe_load((DATA / "overrides.yaml").read_text(encoding="utf-8"))
    for entries in overrides.values():
        for key, fields in (entries or {}).items():
            assert str(fields.get("source", "")).startswith("https://"), key
