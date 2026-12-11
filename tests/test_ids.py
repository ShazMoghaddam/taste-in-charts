"""Checks on the committed matches in data/ids/. These run offline in CI."""

import re

import pandas as pd
import pytest
import yaml

from taste.config import DATA, IDS, KINDS, LISTS
from taste.match import list_key

CONFIDENCES = {"sure", "pinned", "check", "none"}


@pytest.fixture(params=KINDS)
def kind(request):
    return request.param


def test_every_listed_title_has_exactly_one_match_row(kind):
    items = pd.read_csv(LISTS / f"{kind}.csv", dtype=str, keep_default_na=False)
    ids = pd.read_csv(IDS / f"{kind}.csv", dtype=str, keep_default_na=False)
    keys = [list_key(kind, r) for _, r in items.iterrows()]
    assert len(keys) == len(set(keys)), "a title is listed twice"
    assert [list_key(kind, r) for _, r in ids.iterrows()] == keys


def test_ids_are_wikidata_ids_and_confidences_are_known(kind):
    ids = pd.read_csv(IDS / f"{kind}.csv", dtype=str, keep_default_na=False)
    assert set(ids["confidence"]) <= CONFIDENCES
    has_id = ids[ids["confidence"] != "none"]
    assert has_id["qid"].str.fullmatch(r"Q\d+").all()
    assert (ids.loc[ids["confidence"] == "none", "qid"] == "").all()


def test_no_two_titles_share_an_id(kind):
    ids = pd.read_csv(IDS / f"{kind}.csv", dtype=str, keep_default_na=False)
    used = ids.loc[ids["qid"] != "", "qid"]
    assert not used.duplicated().any(), used[used.duplicated()].tolist()


def test_pins_are_well_formed():
    pins = yaml.safe_load((DATA / "pins.yaml").read_text(encoding="utf-8"))
    assert set(pins) <= set(KINDS)
    for entries in pins.values():
        for qid in (entries or {}).values():
            assert qid is None or re.fullmatch(r"Q\d+", qid)
