# Data

Everything here starts from three hand-picked lists and is built by scripts from public sources.

| Folder or file | What it holds |
| --- | --- |
| `lists/` | The titles as picked: films and books from my diary, songs from my two Spotify playlists ("Play list" and "Irani"). Films list the year, which fixes the version where a title was remade (Papillon is the 1973 film); books list the author |
| `pins.yaml` | Hand decisions about Wikidata IDs. These always win over the automatic match |
| `ids/` | The Wikidata ID matched to each title, with a confidence |
| `review/matches.md` | The matches as a table to check by eye, with links to Wikidata |
| `overrides.yaml` | Hand-checked facts that fix or fill in the sources, each with a source link |
| `descriptions.yaml` | A one-line description of every film and book, written for this project, and each book's theme |
| `pairings.yaml` | The report's "films and books that pair" section: editorial, matched by hand, not data |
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
- **True stories:** a film counts as a true story if Wikidata calls it a biographical film or a docudrama, or its main subject is a real person. A film merely set during real events (Titanic) doesn't count. A few true stories Wikidata misses are added in `overrides.yaml`, and `true_story_basis` says why each one counts.
- **Awards:** films carry Oscar wins and nominations from Wikidata, which records them fully. Other awards on Wikidata (BAFTAs, Grammys) are too patchy to chart fairly: Lose Yourself, for example, has none recorded despite winning two Grammys. So they're kept as text in `awards` but not counted or charted.
- **Book years** are the first publication in the original language. Where only a translation's year could be found, `year_note` says so.
- **Book themes** (`theme`) are our own grouping for the themes chart, not a source's.
- **Artist names** follow Spotify. Where MusicBrainz credits an artist under another name (Ye for Kanye West), the Spotify name is used, so no one is counted twice.

## Drawing the charts and the report

```bash
python -m taste.report    # charts/ and docs/index.html, from processed/
```

It needs no network, so CI runs it too and fails if the committed charts or page don't match the data. Every number on the page is worked out from `processed/`, so after a change to a list, run `data/match.py`, `data/build.py`, then this.
