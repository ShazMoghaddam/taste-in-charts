"""The matching rules, checked without touching the network."""

import pandas as pd
import pytest

from taste.match import Candidate, clean_title, fold, people_agree, score, titles_agree


def test_fold_drops_accents_case_and_punctuation():
    assert fold("Beyoncé!") == "beyonce"
    assert fold("'74–'75") == "74 75"


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Dusk Till Dawn (feat. Sia) - Radio Edit", "Dusk Till Dawn"),
        ("This Charming Man - 2011 Remaster", "This Charming Man"),
        ("One Kiss (with Dua Lipa)", "One Kiss"),
        ("Bang Bang (My Baby Shot Me Down)", "Bang Bang (My Baby Shot Me Down)"),
    ],
)
def test_clean_title_drops_spotify_extras_only(title, expected):
    assert clean_title(title) == expected


def test_titles_agree_allows_a_subtitle_on_wikidata_only():
    assert titles_agree("Ikigai: The Japanese secret to a long and happy life", "Ikigai")
    assert titles_agree("Seven", "Se7en")
    assert not titles_agree("Harvest", "Harvest Moon")


def test_people_agree_on_surnames_but_not_empty_names():
    assert people_agree(["Daniel H. Pink"], ["Daniel Pink"])
    assert people_agree(["XXXTENTACION"], ["XXXTentacion"])
    assert not people_agree(["Michael Acton Smith"], [""])
    assert not people_agree(["Carol Dweck"], ["El Hotzo"])


def film(year, label="Titanic", types=frozenset({"Q11424"})):
    return Candidate("Q1", label, "", 0, set(types), year, [])


def test_films_prefer_the_exact_year():
    row = pd.Series({"title": "Titanic", "year": "1997"})
    exact, _, _ = score("films", film(1997), row)
    close, _, close_ok = score("films", film(1996), row)
    assert exact > close
    assert close_ok  # a year out is still accepted, it just ranks lower
