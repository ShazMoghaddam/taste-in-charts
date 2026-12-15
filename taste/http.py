"""A polite, cached HTTP client for Wikidata.

- Wikimedia's rules: name the tool in the User-Agent and don't hammer the
  servers. We wait at least a fifth of a second between requests and back off
  when asked to (HTTP 429), honouring Retry-After.
- Every answer is saved under data/cache/, so re-runs are fast, work offline
  and give the same result. Delete a cached file (or pass refresh=True) to fetch
  it again.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

import requests

from .config import CACHE, USER_AGENT

RETRY_STATUSES = {429, 500, 502, 503, 504}


class Fetcher:
    def __init__(
        self,
        cache_dir: Path = CACHE,
        min_interval: float = 0.2,
        max_retries: int = 5,
        timeout: float = 60.0,
        refresh: bool = False,
    ) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
        self.cache_dir = cache_dir
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.timeout = timeout
        self.refresh = refresh  # True: ignore the cache and ask again
        self._last_request = 0.0

    def get_json(self, url: str, params: dict) -> dict:
        """GET url with params and return the JSON, from the cache when we have it."""
        path = self.cache_dir / cache_key(url, params)
        if path.exists() and not self.refresh:
            return json.loads(path.read_text(encoding="utf-8"))
        data = self._download(url, params)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        return data

    def _download(self, url: str, params: dict) -> dict:
        for attempt in range(self.max_retries + 1):
            wait = self.min_interval - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.monotonic()
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException:
                if attempt == self.max_retries:
                    raise
                time.sleep(2**attempt)
                continue
            if resp.status_code == 200:
                return resp.json()
            # A 500 from the query service is usually a query it can't run, so
            # only try twice. Rate limits (429) and outages get the full retries.
            gave_up = resp.status_code == 500 and attempt >= 1
            if resp.status_code in RETRY_STATUSES and attempt < self.max_retries and not gave_up:
                retry_after = resp.headers.get("Retry-After", "")
                delay = int(retry_after) if retry_after.isdigit() else 2 ** (attempt + 1)
                time.sleep(min(60, delay))
                continue
            resp.raise_for_status()
        raise RuntimeError(f"Failed to fetch {url}")


def cache_key(url: str, params: dict) -> str:
    """A readable folder per endpoint, and a short hash of the exact request.

    The folder name keeps only letters, digits, dots, dashes and underscores, so
    it's a safe file name on every system (no colons from 'Special:EntityData').
    """
    endpoint = re.sub(r"[^A-Za-z0-9._-]+", "_", url.split("//", 1)[-1])
    body = json.dumps(params, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(body.encode()).hexdigest()[:16]
    return f"{endpoint}/{digest}.json"
