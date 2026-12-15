"""Checks on the charts and the report page. These run offline in CI."""

import json
import re

import pytest
import yaml

from taste import charts, site
from taste.config import DATA


@pytest.mark.parametrize("name", charts.BUILDERS)
@pytest.mark.parametrize("theme", charts.THEMES)
def test_every_chart_draws_with_a_heading(name, theme):
    chart = charts.BUILDERS[name](theme)
    options = json.loads(chart.spec)["options"]
    assert options["heading"]
    assert options["theme"] == theme
    assert chart.svg.startswith("<svg")


def test_charts_are_drawn_at_one_of_two_widths():
    for name, build in charts.BUILDERS.items():
        width = json.loads(build("light").spec)["options"]["width"]
        assert width in (charts.WIDE, charts.HALF), name


def test_every_country_can_be_shaded_on_the_map():
    countries = set(charts.country_counts().index)
    assert countries <= set(site.ISO3), f"add to ISO3: {sorted(countries - set(site.ISO3))}"


def test_map_values_run_from_0_to_1_with_hover_text():
    message = site.map_message(site.facts())
    assert max(message["values"].values()) == 1
    assert all(0 < v <= 1 for v in message["values"].values())
    assert message["values"].keys() == message["tips"].keys()
    assert message["tips"]["IRN"] == "4 films, 10 artists"


def test_the_matrix_shows_artists_who_share_songs():
    names, grid = charts.collaboration_pairs()
    assert len(names) <= 10
    assert all(any(row) for row in grid), "everyone on the grid sings with someone else there"
    assert all(grid[i][j] == grid[j][i] for i in range(len(grid)) for j in range(len(grid)))


def test_every_pairing_names_a_listed_film_and_book():
    pairs = yaml.safe_load((DATA / "pairings.yaml").read_text(encoding="utf-8"))
    films = set(charts.load("films")["title"])
    books = set(charts.load("books")["title"])
    for p in pairs:
        assert p["film"] in films, p["film"]
        assert p["book"] in books, p["book"]
        assert p["note"].endswith(".")


@pytest.mark.parametrize(
    ("n", "text"), [(9, "9"), (64, "60+"), (33, "30+"), (193, "190+"), (2345, "2,300+")]
)
def test_counts_are_round_milestones(n, text):
    assert site.plus(n) == text


def test_the_page_shows_every_chart_and_no_leftover_placeholders():
    page = (site.DOCS / "index.html").read_text(encoding="utf-8")
    shown = set(re.findall(r'src="charts/([a-z-]+)-light\.svg"', page))
    assert shown == set(charts.BUILDERS)
    assert not re.search(r"\{[a-z_]+\}", page), "a template field wasn't filled in"
    for name in charts.BUILDERS:
        for theme in charts.THEMES:
            assert (site.DOCS / "charts" / f"{name}-{theme}.svg").exists()
