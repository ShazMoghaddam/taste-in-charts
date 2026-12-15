# Changelog

All notable changes to this project are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [semantic versioning](https://semver.org/).

## [1.0.0] - 2026-12-15

First release: 60+ films, 30+ books and 190+ songs, turned into data, charts and a report page.

### Added
- **The lists:** films and books from my diary, and songs from two Spotify playlists, in `data/lists/`.
- **Matching:** each title matched to Wikidata with a confidence score, a review table to check by eye, and hand decisions in `data/pins.yaml`.
- **The data:** films, books, songs and artists from Wikidata and MusicBrainz (both CC0), with hand-checked fixes in `data/overrides.yaml`, each with a source. One-line descriptions and book themes written for this project.
- **18 charts** in light and dark, drawn with Bezel Charts 1.17.0 across 14 chart types, with a colour mood per section, and a data snapshot beside each.
- **The report page** on GitHub Pages: headline findings, a takeaway under every chart worked out from the data, a World Map shaded by where the lists come from, six films and books that pair (editorial), the full lists, and a two-tone footer.
- **The README's charts block**, built from the same code as the page.
- **Banner and social preview**, drawn from the real data by `assets/build.py`.
- **Checks:** tests on the matches, tables, charts and page, run offline in CI, which also fails if the committed charts, page or README don't match the data. Dependabot and the Redraw charts workflow from Bezel Charts keep chart upgrades hands-free.

### Found along the way
- Two fixes in Shaz's own tools, made while building this: Bezel Charts 1.17.0 added `x-years` for years on a scatter plot's axis, and World Map 1.2.0 fixed custom shading sent from an embedding page.

[1.0.0]: https://github.com/ShazMoghaddam/taste-in-charts/releases/tag/v1.0.0
