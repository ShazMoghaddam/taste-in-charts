<p align="center">
  <a href="https://shazmoghaddam.github.io/taste-in-charts/">
    <img src="assets/banner.png" alt="Taste in Charts: a personal almanac of 60+ films, 30+ books and 190+ songs, with lines showing how each list spreads across the decades from the 1960s to the 2020s." width="100%">
  </a>
</p>

# Taste in Charts

[![Check](https://github.com/ShazMoghaddam/taste-in-charts/actions/workflows/ci.yml/badge.svg)](https://github.com/ShazMoghaddam/taste-in-charts/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![Report](https://img.shields.io/badge/report-live-6E4BD8)](https://shazmoghaddam.github.io/taste-in-charts/)

The films, books and songs that stuck with me, turned into data. 60+ films and 30+ books from my diary, and 190+ songs from two Spotify playlists, matched to open data and drawn as charts: when they're from, who made them, where from, and what they have in common.

**[See the full report →](https://shazmoghaddam.github.io/taste-in-charts/)** One page with 18 charts in light and dark, a shaded world map, films and books that pair, and the full lists.

**Contents:** [Headline findings](#headline-findings) · [Films](#films) · [Books](#books) · [Music](#music) · [Across all three](#across-all-three) · [How it's built](#how-its-built) · [Data](#data) · [Run it](#run-it) · [Layout](#layout)

> 📊 **Every chart here is drawn with [Bezel Charts](https://github.com/ShazMoghaddam/bezel-charts), an open-source
> charts library created by Shaz Moghaddam, the author of this project.** It turns pandas data into clean,
> self-contained SVG charts in one line. `pip install bezel-charts` · [PyPI](https://pypi.org/project/bezel-charts/) ·
> [npm](https://www.npmjs.com/package/bezel-charts). The map on the report page is his
> [World Map](https://github.com/ShazMoghaddam/world-map).

<!-- charts:start -->
## Headline findings

- **1 in 3** films is based on a true story
- **8** films star Leonardo DiCaprio, more than any other actor
- **31 of 33** books are non-fiction
- **1 in 4** songs features another artist
- **1 in 5** songs is sung in Persian
- **2000s** is the top decade for films and songs

## Films

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/films-by-decade-dark.svg"><img src="charts/films-by-decade-light.svg" alt="Films by decade: highest 2000s 23. 1960s 1, 1970s 2, 1980s 4, 1990s 17, 2000s 23, 2010s 15, 2020s 2" width="372"></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/true-stories-dark.svg"><img src="charts/true-stories-light.svg" alt="Films based on true stories: True stories 34%" width="372"></picture>
</p>

- **The 2000s lead** with 23 films. The 1990s and 2000s together hold 40 of the 64.
- **22 of 64 films** are based on real people or events, from biopics to heists.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/actors-dark.svg"><img src="charts/actors-light.svg" alt="Actors who keep coming up · films: 8 rows, each icon 1, highest Leonardo DiCaprio 8. Leonardo DiCaprio 8, Tom Cruise 5, Tom Hanks 5, Russell Crowe 3, Brad Pitt 3, Cameron Diaz 3, Robert De Niro 3, Matt Damon 3" width="760"></picture>
</p>

- **Leonardo DiCaprio** leads 8 films. Tom Cruise and Tom Hanks follow with 5 each. Each dot is a film where they're one of the top three billed.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/oscars-dark.svg"><img src="charts/oscars-light.svg" alt="Oscars won, against nominations: 0 of 8 measures at or above target. Titanic 11, Forrest Gump 6, Saving Private Ryan 5, Rain Man 4, A Beautiful Mind 4, The Departed 4, Good Will Hunting 2, Manchester by the Sea 2" width="760"></picture>
</p>

- **46 Oscars from 158 nominations** across 34 films. Titanic won the most, 11 of its 14. The bar is the wins, the line the nominations.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/runtimes-dark.svg"><img src="charts/runtimes-light.svg" alt="Running times · minutes: 64 values in 6 ranges from 80 to 200, most in 100 to 120" width="372"></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/year-vs-runtime-dark.svg"><img src="charts/year-vs-runtime-light.svg" alt="Year against running time: 64 points" width="372"></picture>
</p>

- **A median of 124 minutes.** The Basketball Diaries is the shortest at 90, Titanic the longest at 194.
- **Older films aren't longer here.** Newer ones run a little shorter, but the link is weak (r = -0.11).

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/film-genres-dark.svg"><img src="charts/film-genres-light.svg" alt="Genres beyond drama · films: highest Crime 18. Crime 18, Biographical 17, Thriller 12, Romance 10, Action 9, War 7, Comedy 7, Comedy drama 7" width="760"></picture>
</p>

- **After drama, the most common genres are crime, biographical and thriller.** Most films have more than one genre, so they count once in each.

## Books

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/book-themes-dark.svg"><img src="charts/book-themes-light.svg" alt="What the books are about: 7 spokes, highest Calm 7. Calm 7, Meaning 7, Mindset 7, Psychology 5, Relationships 3, Society 2, Fiction 2" width="372"></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/fiction-dark.svg"><img src="charts/fiction-light.svg" alt="Fiction or not: total 33 across 2 parts. Non-fiction 31, Fiction 2" width="372"></picture>
</p>

- **Three themes tie at the top**, with 7 books each: calm, meaning and mindset. Each book has one main theme.
- **31 of 33 are non-fiction.** The novels: The Kite Runner and The Boy in the Striped Pyjamas.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/books-by-decade-dark.svg"><img src="charts/books-by-decade-light.svg" alt="When the books came out: 1 series filled over 9 points. 1940s 1, 1950s 1, 1960s 0, 1970s 0, 1980s 1, 1990s 0, 2000s 4, 2010s 15, 2020s 8" width="760"></picture>
</p>

- **23 of 30** dated books came out since 2010. The oldest is Man's Search for Meaning, from 1946.

## Music

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/songs-by-decade-dark.svg"><img src="charts/songs-by-decade-light.svg" alt="Songs by decade: 2 series stacked over 7 points" width="760"></picture>
</p>

- **The 2000s lead** with 63 songs. The Irani playlist peaks later, in the 2020s. 12 songs without a known decade are left out.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/genre-families-dark.svg"><img src="charts/genre-families-light.svg" alt="Music by genre: total 189 across 11 items, largest Hip-hop (19%)" width="760"></picture>
</p>

- **Hip-hop and rock** lead, with 35 and 33 songs. Each song sits in one broad family.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/solo-or-featuring-dark.svg"><img src="charts/solo-or-featuring-light.svg" alt="Solo or featuring: total 193 across 2 parts. Solo 141, Featuring 52" width="372"></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/not-in-english-dark.svg"><img src="charts/not-in-english-light.svg" alt="Songs not in English: 48 of 193. Persian 39, Spanish 5, French 1, Portuguese 1, Turkish 1, Arabic 1" width="372"></picture>
</p>

- **52 songs (a quarter)** feature another artist.
- **48 songs aren't in English.** 39 are in Persian, plus Spanish, French, Portuguese, Turkish and Arabic.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/persian-eras-dark.svg"><img src="charts/persian-eras-light.svg" alt="Persian songs: classic and new wave: 2 series across 6 groups" width="760"></picture>
</p>

- **Persian rap is the new wave.** 8 of the 11 dated Persian rap songs are from the 2020s; the classics are pop.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/collaborations-dark.svg"><img src="charts/collaborations-light.svg" alt="The tightest circle of artists · songs together: 9 rows by 9 columns, from 0 (Mehrad Hidden · Mehrad Hidden) to 2 (Mehrad Hidden · Saman Wilson)" width="760"></picture>
</p>

- **The tightest circle is Persian rap.** Mehrad Hidden, Saman Wilson and Sohrab Mj trade verses most. Each square counts the songs two artists share.

## Across all three

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/taste-by-decade-dark.svg"><img src="charts/taste-by-decade-light.svg" alt="Taste by decade · share of each list: 3 series over 9 points" width="760"></picture>
</p>

- **Films and songs peak together in the 2000s**; books peak in the 2010s. Each line is a share of its own list, so they compare fairly.

<p>
<picture><source media="(prefers-color-scheme: dark)" srcset="charts/countries-dark.svg"><img src="charts/countries-light.svg" alt="Where it all comes from · top 10 countries: 3 series stacked across 10 groups" width="760"></picture>
</p>

- **The US and UK dominate**, with 124 and 57 films, books and artists. Iran comes next, with 14.

<!-- charts:end -->

## How it's built

- **Three hand-picked lists.** Films and books from my diary, and songs from two Spotify playlists ("Play list" and "Irani"), in `data/lists/`. Nothing was added to make the charts look better.
- **Matched to open data.** `data/match.py` finds each title on [Wikidata](https://www.wikidata.org/) and scores the match. Unclear matches are listed in `data/review/` to check by eye, and hand decisions go in `data/pins.yaml`.
- **Facts from two sources.** `data/build.py` pulls years, directors, cast, countries, genres, runtimes, Oscars and authors from Wikidata, and song credits and release years from [MusicBrainz](https://musicbrainz.org/). Both are CC0.
- **Checked by hand.** Where the open data is missing or wrong, a correction with its source goes in `data/overrides.yaml`. One-line descriptions and book themes are written by hand in `data/descriptions.yaml`. No blurbs, posters or covers are copied from anywhere.
- **Numbers come from code.** `python -m taste.report` draws every chart and builds the report page and the charts block above, working out every number and takeaway from the data. So the words can't drift from the charts.
- **CI keeps it honest.** The checks run the tests offline, rebuild the charts, page and README, and fail if anything committed doesn't match.
- **Charts** use 14 [Bezel Charts](https://github.com/ShazMoghaddam/bezel-charts) types, each in light and dark, with a colour mood per section: cinema reds for films, paper and ink for books, neon for music.

## Data

| Source | What it gives |
| --- | --- |
| My diary | The films and books |
| Spotify | The songs, from two playlists |
| [Wikidata](https://www.wikidata.org/) (CC0) | Films: year, director, cast, countries, genres, runtime, Oscars. Books: author, author's country, year. Songs: release year, genres, language |
| [MusicBrainz](https://musicbrainz.org/) (CC0) | Songs: credited artists ("feat."), release years where Wikidata has none, artist genres |
| `data/overrides.yaml` | Hand-checked fixes, each with a source link |

A few things worth knowing:

- **Lead actors** are the top three billed. **Awards** count Oscars only, as other awards are patchy in the open data.
- **True stories** are films Wikidata calls biographical or docudramas, or whose main subject is a real person, plus a few it misses, each with its reason.
- **Covers** use the year of the version on the playlist, with the original credited. Where no year could be found, a rough decade fills in, and is marked as one. Songs with no known decade are left out of the decade charts.
- **The pairings** on the report page are editorial, matched by hand, not data.

See [`data/README.md`](data/README.md) for every file, rule and caveat.

## Run it

```bash
git clone https://github.com/ShazMoghaddam/taste-in-charts.git
cd taste-in-charts
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m taste.report   # charts, report page and README block, from data/processed (offline)
pytest
```

To rebuild the data from the sources, which needs a network connection:

```bash
python data/match.py     # match the lists to Wikidata, about a minute once cached
python data/build.py     # the clean tables, about ten minutes the first time
python -m taste.report
python assets/build.py   # banner and social preview (needs rsvg-convert and the fonts)
```

## Layout

```
data/        the lists, matches, hand fixes, descriptions and the clean tables
taste/       matching, building, charts, the report page and the banner
charts/      every chart as SVG, in light and dark, with a data snapshot of each
docs/        the report page (GitHub Pages), built by python -m taste.report
assets/      banner and social preview, built by assets/build.py
tests/       checks on the matches, the tables, the charts and the page
```

## Licence

[MIT](LICENSE). The data from Wikidata and MusicBrainz is CC0.

---

Created by **Shaz Moghaddam** · London  
[Website](https://shazmoghaddam.github.io/) · [LinkedIn](https://www.linkedin.com/in/shazmoghaddam/)
