# Publication enrichment

The website reads `_data/publication_enrichment.yml` at build time. Visitors make no OpenAlex, Crossref or publisher API requests. BibTeX panels fetch local files from `download/`. Citation counts have been removed from all publication lists and individual pages. Historical OpenAlex results remain in the local audit data, but no templates read or display them. The same controls work in the main catalogue, related lists and individual publication pages.

See [the retrieval report](publication-enrichment-report.md) for current coverage, source provenance and bibliographic discrepancies.

## Run manually

From the repository root, using Python 3.10 or later:

```sh
python3 -m venv /tmp/publication-enrichment-venv
. /tmp/publication-enrichment-venv/bin/activate
python3 -m pip install -r scripts/requirements/publication-enrichment.txt
python3 scripts/enrich_publications.py --bibtex-only --fill-from-metadata --dry-run
python3 scripts/enrich_publications.py --bibtex-only --fill-from-metadata
```

Useful options:

```sh
# Retry missing exports without querying citation counts; retain valid local BibTeX.
python3 scripts/enrich_publications.py --bibtex-only --fill-from-metadata --refresh

# Work on one exact, case-sensitive publication filename stem.
python3 scripts/enrich_publications.py --bibtex-only --publication 2025_Gao_B_p-neurips_coloke

# Replay saved HTTP responses without network access.
python3 scripts/enrich_publications.py --bibtex-only --offline
```

`--dry-run` leaves BibTeX and website metadata untouched, but may populate the ignored HTTP cache. `--cache PATH` changes the cache location. Normal runs reuse same-day responses. `--refresh` retries cached failures as well as successes. Requests are throttled, with bounded retries for rate limits. Each publication’s progress is saved atomically, so a failed run can be resumed.

`--bibtex-only` skips all OpenAlex requests and preserves historical local results. The legacy citation-refresh mode is retained for audit purposes; it does not restore citation displays. OpenAlex responded without a key during the initial run. If a key is needed, set `OPENALEX_API_KEY` in the process environment through your usual secret manager or CI secret. The script sends it only in an Authorization header to `api.openalex.org`; it does not put it in URLs, generated data, cache files or client code. Do not commit credentials. No scheduled GitHub Actions workflow has been added.

## Records and verification

- Publication identifiers come from `_publications/*.md` filename stems. Front matter remains authoritative and is never rewritten.
- `_data/publication_sources.yml` contains verified official record URLs, DOI overrides and published-title aliases. Add reviewed corrections here; do not infer acceptance from the existence of a preprint.
- Existing valid `.bib` or legacy `.txt` entries are retained byte-for-byte. Missing entries are saved as `download/<exact-publication-id>.bib`. The display prefers `.bib` and hides malformed or superseded legacy records. A newly available verified file can enable a button previously suppressed by `nobib: true`.
- For published papers, official publisher/conference exports take priority where located; DOI deposits and official Crossref/DataCite exports are fallbacks. Preprints may use HAL BibTeX: an existing `hal` URL is preferred, otherwise the HAL API is searched by title and checked against all authors and year. The export is checked against HAL metadata, including author order and year. HAL API hosts are permitted for preprints and explicitly reviewed `hal_bibtex: true` records only. Published records must also match the venue; a later conference version is not substituted for a workshop paper. An explicit host allowlist also checks redirects. No new BibTeX is requested from arXiv. With `--fill-from-metadata`, records without a matching export receive a minimal entry formatted from existing publication metadata. These entries are marked `curated`, carry explicit provenance and a comment distinguishing them from publisher exports, and omit unknown DOI, pages, publisher and volume information. Reviewed `bibtex_fields` overrides can preserve full author names and order from original author materials. Existing thesis citations may remain available.
- Title, author surnames and order, venue, year, DOI and pages are checked where official fields are available. Missing fields are not invented. Published names, including Frécon, remain as exported. Normalization of accents and the Frécon/Patracone name change is used only for matching.
- Publisher/DOI disagreement requires a documented source override or manual review. Invalid existing `.bib` files are reported without being overwritten. Curated page titles, years and author ordering stay unchanged even when an official citation differs.

In the retained legacy citation-refresh mode, OpenAlex is queried per publication, never through an author profile. Matching uses DOI, then a configured OpenAlex ID, then title, all author surnames, year and venue. The script prefers a published record over preprint records and never adds counts across versions. If only a unique exact-title, same-author, same-year repository record is indexed for a published work, its individual count can be retained with `published_version: false` and an explicit note. Different workshop titles are not assigned a later conference paper’s count.

The manifest distinguishes `matched` (including a true zero), `ambiguous`, `unmatched` and `error`. Matched entries store the OpenAlex ID, count, work URL, citing-works URL and retrieval date, plus match evidence. Ambiguous candidates are recorded for review and remain hidden. Cached responses retain their original HTTP retrieval date. A failed refresh preserves the last successful count and its date only if the publication metadata fingerprint is unchanged, and records the refresh error.

## Validation

```sh
python3 -m unittest discover -s tests -p test_publication_enrichment.py
```

The tests cover publisher-source restrictions, HAL record scope and venue checks, curated entries without invented fields, BibTeX-only updates without OpenAlex requests, BibTeX preservation and parsing, author-order checks, version preference without summing, DOI validation, zero/missing distinctions, credential handling, cached retrieval dates and refresh failures. After changing sources or matching rules, review the manifest diff and the rendered BibTeX panels before considering scheduled synchronization.
