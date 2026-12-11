"""Paths shared by the pipeline, the tests and (later) the report."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LISTS = DATA / "lists"  # the titles, as picked by hand
IDS = DATA / "ids"  # the Wikidata ID chosen for each title
CACHE = DATA / "cache"  # saved Wikidata answers (git-ignored)
REVIEW = DATA / "review"  # match tables to check by eye
PROCESSED = DATA / "processed"  # the clean output the report reads

KINDS = ("films", "books", "music")

# Wikimedia asks every tool to name itself and give a way to get in touch.
USER_AGENT = (
    "taste-in-charts/0.1 (https://github.com/ShazMoghaddam/taste-in-charts; "
    "https://shazmoghaddam.github.io/) python-requests"
)
