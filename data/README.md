# Data

Everything here starts from three hand-picked lists and is built by scripts from public sources.

| Folder or file | What it holds |
| --- | --- |
| `lists/` | The titles as picked: films (from my diary), books (from my diary) and songs (from two Spotify playlists, "Play list" and "Irani") |
| `pins.yaml` | Hand decisions about Wikidata IDs. These always win over the automatic match |
| `ids/` | The Wikidata ID matched to each title, with a confidence |
| `review/matches.md` | The matches as a table to check by eye, with links to Wikidata |
| `cache/` | Saved Wikidata answers (git-ignored). Delete it, or pass `--refresh`, to ask again |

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
