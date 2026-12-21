# Automatic CV

The first version contains only the header and **Education and professional experience**. Typst generates an English A4 PDF, including the 2021 IIT external-collaborator appointment documented in the About biography. The six visible timeline entries keep their existing content and logos.

## Shared sources

| Information | Authoritative source |
| --- | --- |
| Name | `_config.yml`: `title` |
| Email and documented professional identifiers | `_config.yml`: `author` |
| Website URL | `_config.yml`: `url` if set; otherwise `CNAME` |
| Current appointment, research field and PDF path | `_data/profile.yml` |
| Dates, positions, degrees and affiliations | `_data/timeline.yml` |
| PDF layout | `cv/cv.typ` |
| Compiler version and official release checksum | `cv/toolchain.json` |

Timeline descriptions are structured `details` rather than embedded HTML. Each detail has a `label` and either a `value` or a list of institution `parts`. About renders these details, while the CV selects concise institutional/program information and omits supervisors, thesis titles and research keywords. `show_in_about: false` keeps supplementary documented facts out of the visible timeline; they remain available to the CV. An optional `degree` field supplies the precise degree wording to the CV and biography without changing the visible timeline’s short title. Each entry has a stable, unique `id`; `profile.current_appointment` selects the ongoing role and affiliations used by both About and the CV header.

Edit these shared sources, not a second CV database. The About introduction derives its current role and affiliations from the same appointment as the CV. The older `timeline (copie).yml` backup is not used.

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

The template uses Typst’s embedded Libertinus Serif font with system fonts disabled. No remote fonts, Typst packages, creation timestamps or manually maintained CV content are required. Generated input and the compiler are cached under `.cache/cv/`. The PDF is written atomically to:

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

The checker verifies selectable text, dates, source ordering, A4 size and clickable contacts. After a normal Jekyll build:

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

The one-page PDF was compiled and visually inspected. All four shared-data tests pass, and the complete production Jekyll build passes with Bundler’s CI `vendor/bundle` layout and with a non-empty project base URL. The PDF/content/link checks confirm that the published artifact contains the current PDF, omits build dependencies, and preserves the six visible About timeline entries.

The first GitHub run passed CV generation and verification but failed during website building. A local reproduction with the CI dependency layout found Jekyll reading a gem’s example post as content; excluding `vendor` fixes that failure. This follow-up fix has not been pushed or run on GitHub yet. A separate managed branch-publishing workflow also ran, so the repository’s Pages source must be GitHub Actions to avoid competing publication paths.

Reference: [Typst CLI](https://github.com/typst/typst), [GitHub Pages custom workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
