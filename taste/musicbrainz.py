"""Small helpers for MusicBrainz, the open music database.

MusicBrainz is much stronger than Wikidata on Persian and older music, and it
records when each recording was first released and who is credited on it
(main artist and "feat." guests). Its rules: at most one request a second, and
a User-Agent that names the tool and a way to get in touch. It answers "503
busy" now and then; the Fetcher waits and tries again.
"""

from __future__ import annotations

from .http import Fetcher

API = "https://musicbrainz.org/ws/2"


def fetcher() -> Fetcher:
    """A Fetcher paced for MusicBrainz (just over a second between requests)."""
    return Fetcher(min_interval=1.1, max_retries=8)


def lucene(text: str) -> str:
    """Quote text for a MusicBrainz search, escaping its special characters."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def search_recordings(f: Fetcher, title: str, artist: str, limit: int = 25) -> list[dict]:
    """Recordings whose title and artist match, best first.

    25 results, not the usual 10: a well-known song has many releases, and the
    earliest one is often not in the top 10.
    """
    query = f"recording:{lucene(title)} AND artist:{lucene(artist)}"
    data = f.get_json(f"{API}/recording", {"query": query, "fmt": "json", "limit": limit})
    return data.get("recordings", [])


def artist(f: Fetcher, mbid: str) -> dict:
    """One artist, with its genres, tags and links (including its Wikidata ID)."""
    return f.get_json(f"{API}/artist/{mbid}", {"inc": "genres tags url-rels", "fmt": "json"})


def wikidata_id(artist_data: dict) -> str:
    """The artist's Wikidata ID from its MusicBrainz links, or ''."""
    for rel in artist_data.get("relations", []):
        url = rel.get("url", {}).get("resource", "")
        if rel.get("type") == "wikidata" and "/wiki/Q" in url:
            return url.rsplit("/", 1)[-1]
    return ""
