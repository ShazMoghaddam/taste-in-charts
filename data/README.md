# Data

Everything here starts from three hand-picked lists and is built by scripts from public sources.

| Folder or file | What it holds |
| --- | --- |
| `lists/` | The titles as picked: films (from my diary), books (from my diary) and songs (from two Spotify playlists, "Play list" and "Irani") |
| `pins.yaml` | Hand decisions about Wikidata IDs. These always win over the automatic match |
| `ids/` | The Wikidata ID matched to each title, with a confidence |
| `review/matches.md` | The matches as a table to check by eye, with links to Wikidata |
| `overrides.yaml` | Hand-checked facts that fix or fill in the sources, each with a source link |
| `processed/` | The clean tables the report reads: `films.csv`, `books.csv`, `music.csv`, `artists.csv` |
| `review/films.md` | Each film's director and lead actors, to check by eye |
| `cache/` | Saved Wikidata and MusicBrainz answers (git-ignored). Delete it, or pass `--refresh`, to ask again |

## Matching titles to Wikidata

```bash
python data/match.py                 # all three lists, about a minute once cached
python data/match.py --only music    # one list
python data/match.py --refresh       # ask Wikidata again instead of using the cache
```

Every film, book and song on Wikidata has a fixed ID (a "Q number"). `match.py` finds it for each title:

- **Films and books:** search the title, then keep the candidate of the right kind (a film, a book) whose year or author agrees with the list.
- **Songs:** searching song titles works badly ("Hello" and "Roses" match hundreds of things), so it finds each artist first, then looks through the songs that artist performs. The original single wins over later recordings of the same song.

Each match gets a confidence:

| Confidence | Meaning |
| --- | --- |
| `sure` | Right kind of thing, and the title and the year, author or artist agree |
| `pinned` | Chosen by hand in `pins.yaml` |
| `check` | A likely match where something didn't line up. Not used until it's pinned |
| `none` | Not on Wikidata. The facts come from hand-checked overrides instead |

Once a match is confirmed, pin it if it isn't `sure`, so later runs can never drift to a different film or song with the same name.

## Building the clean tables

```bash
python data/build.py    # about ten minutes the first time, seconds once cached
```

| Source | What it gives |
| --- | --- |
| [Wikidata](https://www.wikidata.org/) | Films: year, director, cast, countries, language, genres, runtime, Oscars. Books: author, author's country, year, genres, language. Songs: release date, genres, language, awards. Artists: country |
| [MusicBrainz](https://musicbrainz.org/) | Songs: first release date (where Wikidata has none), credited artists ("feat."), artist genres |
| `overrides.yaml` | Fixes where a source is wrong, and facts for titles neither source has |

Which source wins, highest first: `overrides.yaml`, then Wikidata, then MusicBrainz. Every song row records where its year came from (`year_source`).

A few rules worth knowing:

- **Lead actors** are the first three in Wikidata's cast list, which is nearly always billing order. Films where it isn't are fixed in `overrides.yaml`.
- **Song years** come from Wikidata when it has the song, because MusicBrainz's earliest release can be a demo or a mislabelled bootleg. MusicBrainz fills the gaps.
- **Covers** keep the year of the version on the playlist, with the original artist and year in `cover_of` and `original_year`.
- **Genre families** (`genre_family`) group the many detailed genres into a dozen broad ones for the charts. A song with no genre on either source is left blank, never guessed.
- **Artist country** is citizenship or country of origin from Wikidata, not where an artist is based now.
