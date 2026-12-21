# Automatic CV

The CV contains the header, **Academic appointments & education**, **Research funding and leadership**, and **Publications**. Typst generates an English A4 PDF, including the 2021 IIT external-collaborator appointment documented in the About biography. The six visible website timeline entries keep their existing content and logos.

## Shared sources

| Information | Authoritative source |
| --- | --- |
| Name | `_config.yml`: `title` |
| Email and documented professional identifiers | `_config.yml`: `author` |
| Website URL | `_config.yml`: `url` if set; otherwise `CNAME` |
| Current appointment, research field and PDF path | `_data/profile.yml` |
| Dates, positions, degrees and affiliations | `_data/timeline.yml` |
| Research funding, roles, periods and project titles | `_grants/*.md` front matter |
| Publications, authors, years and supervised author IDs | `_publications/*.md` front matter |
| Venue names, types and verified rankings | `_data/venues.yml` |
| Supervised author names and aliases | `_data/students.yml` |
| Additional verified publication links | `_data/publication_sources.yml` |
| PDF layout | `cv/cv.typ` |
| Compiler version and official release checksum | `cv/toolchain.json` |

Timeline descriptions are structured `details` rather than embedded HTML. Each detail has a `label` and either a `value` or a list of institution `parts`. About renders these details, while the CV selects concise institutions and short research summaries from the same data. Supervisors and lengthy project descriptions are omitted; the short PhD title is retained. `show_in_about: false` keeps supplementary documented facts out of the visible timeline; they remain available to the CV. An optional `degree` field supplies the precise degree wording to the CV and biography without changing the visible timeline’s short title. Each entry has a stable, unique `id`; `profile.current_appointment` selects the ongoing role and affiliations used by both About and the CV header.

Records sharing a `position_group` are combined only in the CV. The two associate-professor records become one 2022–Present appointment, using the latest affiliations with “since 2023.” Their website entries stay separate. All seven source records are represented by six CV rows; the generated `source_ids` retain the correspondence. A detail’s optional `short_name` supplies a compact institutional name without altering the website text.

Edit these shared sources, not a second CV database. The About introduction derives its current role and affiliations from the same appointment as the CV. The older `timeline (copie).yml` backup is not used.

## Research funding and leadership

The generator reads all grant records directly from the website’s `_grants` collection,
including completed awards. It groups them by PI, Co-PI and Partner, sorting each group
by starting year, newest first (then title and identifier for stable ties). The two
UNIKPiML awards remain separate because they have different funders and funding.

Each compact entry contains its title, dates, optional project subtitle, funder and
recorded funding. Missing amounts are omitted; annual amounts such as `€8k/year` and
non-monetary support such as `1 PhD` are retained verbatim. No funding totals or
assumptions about personal versus consortium shares are added. Grant Markdown bodies,
logos and publication lists are not imported. The section begins on a new page,
with individual entries kept together and role headings attached to their first entry.

Edit the existing grant front matter to update the CV automatically through the same
GitHub Actions build. A malformed record, unsupported role or invalid year fails the
build rather than silently dropping an award.

## Publications

All records in `_publications` are included, including preprints, workshops and the
thesis. The section begins on a new page and uses compact numbered entries with year
headings. Titles, author order and spelling, and publication years are taken verbatim
from front matter, including the former surname Frécon/Frecon. The year field governs
ordering even when it differs from the filename prefix.

The ordering matches the website: newest years first, then A*/Q1, A/Q2, preprints,
and all remaining entries within each year. Filename ties follow the website’s
reverse order. Venue names, acronyms, types and verified ranks come from the shared
venue catalogue. An explicit type override cannot inherit a different venue type’s
ranking. Ranking labels link to their documented source.

The CV author’s name is bold; names matched through each publication’s
`supervised_authors` IDs and the shared student aliases are underlined. Duplicate
student records for successive supervision periods share their aliases. Unknown or
unmatched supervised-author references fail clearly rather than underline the wrong
person. A short note explains the underlining once, at the beginning of the section.

Paper titles are clickable. Link precedence is: available local PDF unless `nopdf`
is true; explicit PDF URL; HAL/arXiv record; documented supplementary HAL record;
DOI; official publication record; existing website publication page. The local PDF
and website links respect the configured website/base URL. No external API requests
are needed to generate the publication section. Abstracts, grant associations,
thumbnails, citation counts and BibTeX contents are not printed.

## Build locally

One-time Python dependency setup (Python 3.9+; CI uses Python 3.12):

```sh
python3 -m pip install -r scripts/requirements/cv.txt
```

Generate the PDF with one command:

```sh
python3 scripts/build_cv.py
```

On Linux x86-64, this downloads the pinned Typst compiler from its official GitHub release if needed and verifies its SHA-256 checksum. On other platforms, install the exact version in `cv/toolchain.json` and put it on `PATH`, or set `TYPST_BIN` to that executable. An explicitly supplied compiler with the wrong version fails clearly.

The template uses the website’s Poppins typeface, bundled under `cv/fonts/` with its SIL Open Font License and provenance. System fonts are disabled. The palette uses dark green `#315E51`, main text `#202523`, secondary text `#717B76` and separators `#E3EBE6` on white. A compact text timeline has right-aligned dates; the current appointment’s light-background logos appear only in the header, preserving their aspect ratios. The footer contains the name and page number.

No remote fonts, Typst packages, creation timestamps or manually maintained CV content are required. Generated input and the compiler are cached under `.cache/cv/`. The PDF is written atomically to:

```text
assets/cv/Jordan_Patracone_CV.pdf
```

The PDF and cache are ignored by Git. There are no generated-file commits. Sources and build scripts are excluded from the public website, while `assets/cv/` is included.

`vendor`, `Gemfile` and `Gemfile.lock` are also excluded. The Ruby setup action installs gems under `vendor/bundle`; without this exclusion Jekyll processes the gems' example posts as website content and fails on their template dates. The published-artifact checker rejects these dependency files as a regression check.

Optional checks, using Poppler (`poppler-utils` on Ubuntu):

```sh
python3 -m unittest discover -s tests -p test_cv.py -v
python3 scripts/check_cv.py
```

The checker verifies selectable text, career/grant dates, publication years, author order, venues and ranks, source ordering, funding details, A4 size and clickable links. After a normal Jekyll build:

```sh
python3 scripts/check_cv.py --site-dir _site
```

For a project Pages site, pass the build’s base path with `--baseurl /repository-name`. The About link uses Jekyll’s `relative_url` filter, and the checker verifies that the published PDF is byte-identical to the generated one and that the link includes the correct base path.

## GitHub Actions and publication

The existing `.github/workflows/jekyll.yml` is extended; there is one Pages deployment pipeline. Pushes to `master` or `main` and manual `workflow_dispatch` runs build the CV and website. All pull requests validate the same compilation and website output but cannot upload or deploy Pages artifacts.

Only a successful push/manual build on the repository’s actual default branch deploys. The repository currently uses `master`; the previous workflow only watched `main`. Relevant data/template/script changes therefore automatically produce a matching PDF. Other website changes also rebuild the same combined artifact, avoiding an outdated or omitted CV.

The order is: shared-data tests → pinned Typst PDF → PDF checks → Jekyll → published PDF/About-link checks → Pages artifact upload → deployment. Compilation, missing entries, stale output or a broken download link fails the build before deployment. The existing Gemfile and GitHub Pages plugin selection are retained. The unlinked `_bibliography/references.bib` input is excluded from automatic HTML conversion because the legacy Scholar converter is incompatible with modern Ruby; the source remains unchanged, and the blog’s rendered references still use `_data/bibliography.yml`.

The published URL is `/assets/cv/Jordan_Patracone_CV.pdf`, linked as **Download CV (PDF)** from About. The file is part of the deployed `_site` artifact, not only a temporary Actions download. No navigation item is created.

GitHub repository **Settings → Pages → Source** must use **GitHub Actions** for custom artifact deployment. This change does not modify remote repository settings or push commits. Actual Actions execution, environment approvals and public deployment can only be verified after the changes are pushed and the workflow runs.


## Validation status

The five-page PDF was compiled and visually inspected. All eight shared-data tests pass, covering the career timeline, 13 grants and 42 publications, automatic propagation of edits, author formatting metadata, ranking/type overrides, omitted unknown amounts and malformed input. The complete production Jekyll build passes with Bundler’s CI `vendor/bundle` layout. The PDF/content/link checks confirm that the published artifact contains the current PDF, omits build dependencies, and preserves the six visible About timeline entries. Publication order is compared against the rendered website catalogue, and local publication link targets must exist in the published output. The download link was also checked with a non-empty project base URL during the initial implementation.

The first GitHub run passed CV generation and verification but failed during website building. A local reproduction with the CI dependency layout found Jekyll reading a gem’s example post as content; excluding `vendor` fixes that failure. The revised CV design has been verified locally; no remote workflow run or deployment was triggered as part of this design change. A separate managed branch-publishing workflow also ran during the initial implementation, so the repository’s Pages source must be GitHub Actions to avoid competing publication paths.

Reference: [Typst CLI](https://github.com/typst/typst), [GitHub Pages custom workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
