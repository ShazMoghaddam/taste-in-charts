# Security policy

## Reporting a problem

If you find a security issue, such as an unsafe dependency, a way to make the pipeline run untrusted code, or a problem with the report page, please report it privately through [GitHub's private vulnerability reporting](https://github.com/ShazMoghaddam/taste-in-charts/security/advisories/new) rather than opening a public issue.

You can expect a reply within a week.

## Secrets

The project needs none. Wikidata and MusicBrainz are public and need no keys, and the report page is static.

## The report page

The page embeds [World Map](https://github.com/ShazMoghaddam/world-map) in an iframe and talks to it only through `postMessage`. World Map accepts commands only from the page that embeds it.

## Supported versions

Only the latest version on `main` is supported.
