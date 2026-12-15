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
    for kind in ("films", "books", "music"):
        for key, fields in (overrides.get(kind) or {}).items():
            assert str(fields.get("source", "")).startswith("https://"), key


def test_decades_follow_the_year_or_are_marked_as_estimates():
    music = load("music")
    dated = music["year"] != ""
    expected = music.loc[dated, "year"].str[:3] + "0s"
    assert music.loc[dated, "decade"].eq(expected).all()
    assert music.loc[~dated & music["decade"].ne(""), "decade_source"].eq("estimate").all()


@pytest.mark.parametrize("kind", ["films", "books"])
def test_every_film_and_book_has_a_short_description(kind):
    descriptions = load(kind)["description"]
    assert descriptions.ne("").all()
    assert descriptions.str.len().le(120).all(), "keep descriptions to one short line"


def test_true_stories_say_why():
    films = load("films")
    true = films["true_story"] == "True"
    assert films.loc[true, "true_story_basis"].ne("").all()
    assert films.loc[~true, "true_story_basis"].eq("").all()


def test_every_book_has_a_theme_and_a_kind():
    books = load("books")
    assert books["theme"].ne("").all()
    assert books["kind"].isin({"fiction", "non-fiction"}).all()
