# Automatic academic CV

The full and short CVs are generated from the website’s structured data with Typst, then included
in the existing Jekyll/Pages deployment. Edit the shared sources rather than the
PDF or a second CV database. Generated PDFs and caches are ignored by Git.

## Shared sources

| Information | Authoritative source |
| --- | --- |
| Name, email, optional professional identifiers | `_config.yml`: `title`, `author` |
| Header portrait | `_config.yml`: `author.image` (existing local website image) |
| Website and base path | `_config.yml`: `url`, `baseurl`; `CNAME` fallback |
| Current appointment, previous surname, research statement, PDF path | `_data/profile.yml` |
| Appointments, degrees, institutions, header logos | `_data/timeline.yml` |
| Research themes informing the shared statement | `_research/*.md` |
| Funding and project roles | `_grants/*.md` |
| Scientific coordination roles | `_data/responsibilities.yaml`; grant `responsibility_id` references |
| People, supervision status, short topics, co-supervisors, subsequent positions | `_data/students.yml` |
| Papers, author order, supervision associations, acceptance status | `_publications/*.md` |
| Venue names and types | `_data/venues.yml` |
| Official paper URLs and DOI supplements | `_data/publication_sources.yml`, existing `download/*.bib` / `*.txt` |
| Lectures and workshop presentations | `_data/invited_talks.yaml`, `_data/presentations.yaml` |
| Event organization, reviewing, outreach | `_data/scientific_animation.yaml`, `_data/reviews.yaml`, `_data/dissemination.yaml` |
| Teaching and coordination | `_data/teaching_load.yml`, earlier `_data/teaching.yml` |
| English labels and institutional spelling | `_data/teaching_load_translations.yml` |
| Course materials, academic levels and title associations | `_courses/*.md` |
| Presentation, bundled fonts and pinned compiler | `cv/cv.typ`, `cv/fonts/`, `cv/toolchain.json` |
| Short CV presentation and output location | `cv/short.typ`, `_data/profile.yml`: `short_cv_pdf` |

## Two-page short CV

The short CV is a separate, research-focused PDF generated from the same exported
data. It reuses the portrait, affiliations, contact links, English text and green
visual identity. There is no separate biography or publication database.

Its automatic selection is:

- The shared research statement and all career entries, with concise institution
  details rather than research keywords or thesis descriptions.
- Up to five PI/Co-PI awards whose end year has not passed: featured leadership
  awards first in the full CV's order, followed by the most recently started
  awards. Partner roles and unspecified amounts are not printed in this variant.
- Up to three newest papers marked `selected: true`, using the existing
  year/ranking order; plus overall journal/conference counts and rank breakdowns.
  The selected flag is shared with the homepage. Author order, bold self-names and
  underlined supervised authors are retained. The thesis is excluded.
- Current PhD/postdoc supervision; two latest documented invited lectures; two
  event-organization entries, concise reviewing and current institutional service.
- Courses and educational coordination in the latest documented teaching year.

Earlier service details, interns and the complete teaching/publication lists remain
available in the full CV, linked from each short-CV footer. No forced page breaks
are used. Typst compilation **fails if the short CV exceeds two pages**, and the
PDF checker independently enforces this limit and checks intact entries and links.
Future content growth must be addressed by reviewing the short selection/layout,
not by clipping content or silently shrinking fonts.

Both PDFs are generated with:

```sh
python3 scripts/build_cv.py
```

To rebuild only the short version, use:

```sh
python3 scripts/build_cv.py --variant short
```

The stable short URL is `/assets/cv/Jordan_Patracone_Short_CV.pdf`. About has distinct
**Full CV** and **Short CV** buttons, both opening PDFs in a new tab and respecting
`baseurl`. The existing Actions workflow builds and validates both before the
single website deployment; pull requests validate without publishing.

The homepage and CV consume the same `profile.research_statement`. Beneath the
paragraph, the CV shows current research themes as compact outlined labels sized
to their text, flowing naturally across lines. Names and ordering come from
`_research/` records with `status: present`;
each label links to its research page using the site's configured URL/base path.
No separate theme list is maintained for the CV.
The About page’s visible timeline remains unchanged. Its two associate-professor
records share `position_group` and form one 2022–Present CV appointment, retaining
the MALICE affiliation since 2023. Supplementary details can use
`show_in_about: false` without being hidden from the CV.

## Organization and typography

The eight sections are Research interests; Education and professional experience;
Research funding and projects; Research supervision; Publications; Invited talks
and seminars; Academic service; Teaching. Appointments and education share one
reverse chronological timeline with right-aligned dates. Event organization and
outreach are retained under Academic service; teaching coordination leads Teaching.

Poppins is bundled with its SIL Open Font License for reproducible compilation
with system fonts disabled. The palette uses `#315E51` accents, `#202523` main text,
`#535E58` secondary text and `#E3EBE6` separators on white. Institutional logos are
restricted to the header and preserve their aspect ratios. The header reuses the
website portrait, displayed beside the name with a compact square crop and no
distortion. An unavailable portrait is omitted automatically. Font sizes and entry
spacing favor readability without targeting a fixed page count.

There are no forced page breaks. Section/subsection blocks are sticky, individual
entries are unbreakable, and page headers query Typst metadata to show the section
name followed by “(continued)” when necessary. Footers retain the name and page
number. Publication titles, authors and venues stay on the same page.

## Funding and supervision

Funding, supervision, invited talks, academic service and teaching entries use a
small green bullet and a 4 mm hanging indent. Titles and supporting details share
the same left edge; dates remain right-aligned and subsection headings stay at the
main margin. Teaching course titles use the same inset within the table, preserving
alignment of its level, hours and period columns.

Funding is grouped by PI, Co-PI and Partner, newest first. MONALISA and DYNAMO are
prominent, with acronym, programme and full title. DYNAMO’s scientific coordination
role and French–Italian institutional context are resolved through its shared
responsibility record and shown once under funding, avoiding a duplicate service
entry. The two UNIKPiML awards
remain separate: they have different funders and funding sources.

Unqualified amounts are **omitted** from the CV. Existing website amounts remain
unchanged. To show a confirmed amount, use `amount_scope: team` or
`amount_scope: consortium` with the existing `amount`, or provide explicit
`team_amount` and/or `consortium_amount` fields. The CV labels these “Team funding”
and “Consortium budget” and never calculates a combined total. Scope must be
confirmed rather than inferred from the investigator role.

Supervision separates PhD students, postdoctoral researchers and research interns,
then current/former members. Explicit `status` fields take priority; internship
status can be inferred from documented month ranges at build time. Upcoming and
unspecified periods remain distinct rather than being silently omitted or called
former. Postdoc/PhD entries use `research_topics` (falling back to the documented
project title), retain co-supervisors and subsequent positions, and select concrete
publication outcomes through `supervised_authors`. Accepted outcomes appear in the
same format as published outcomes;
workshops remain identified as workshops. Internships use a more compact layout.

## Publications and status

The CV groups papers into peer-reviewed journal articles; international
peer-reviewed conference proceedings; preprints; workshops and other scientific
communications. Each category is reverse chronological. The website’s existing
publication ordering and ranking UI are unchanged. A compact summary table counts
published/accepted journal and conference papers, with journal totals broken down
into Q1, Q2 and Other, and conferences into A*, A, B and Other using shared venue
rankings. Unranked and other ranks fall under Other. The total follows each ranking
breakdown, with a thin vertical divider between the journal and conference groups.
Workshops, manuscripts,
unconfirmed submissions and the thesis are excluded from these counts; workshop
papers remain in the publication list. Individual CV entries omit rank/quartile badges and
citation counts.

The database has 42 records. The CV prints 41 papers in the four categories and
links the doctoral thesis under Education and professional experience instead of creating a redundant thesis
publication category. Your names under both surnames are bold; explicitly matched
supervised authors are underlined, explained once at the section’s start.

Set a publication’s `status` to `accepted`, `forthcoming`, `in_press`, `published`,
`submitted` or `under_review` as appropriate. The ICLR 2027 paper is explicitly
`accepted`, confirmed by the author, and displayed like the other conference
papers without an acceptance label. This applies to confirmed accepted,
forthcoming and in-press papers throughout the CV. A future
venue/year alone does not establish acceptance: unconfirmed or submitted records
are shown with the manuscripts and an explicit status label. Publication years
remain authoritative even if a filename has an older year prefix.

Title links prioritize official publication URLs, then DOIs from the shared
metadata or existing BibTeX. Repository records are used for preprints and where
no publisher record is documented. Existing local PDF or website links remain the
fallback when no official record is available; no URLs or identifiers are invented.
No external API calls are made while generating the CV. Optional `author.orcid`,
`author.google_scholar` (or `scholar`) and `author.hal` fields produce discreet header
links when documented; unavailable/unverified identifiers are omitted.

## Teaching, talks and service

Teaching has four parts: Teaching coordination; Courses taught; Project and
internship supervision; Earlier teaching experience. Responsibilities are grouped
by course/block coordination versus programme responsibilities. The role is printed
once as a subgroup heading. Known label changes are joined through the shared
`responsibility_aliases` mapping; cleaning a printed label does not merge unrelated
roles. The original FM37 and numbered tracker labels remain unchanged in source.

Courses use one borderless table with Course, Level, h/year and Period columns.
Institution bands are part of that table; the column headings appear once and
repeat only on continuation pages. Small clickable external-link icons follow
course titles when materials exist; a single legend explains them. Names remain
plain text and there is no separate materials action row. Matching uses the
authored course title and optional `teaching_titles` aliases referencing original
tracker titles; changing an English translation does not break these associations.
Different courses remain separate even when they link to the same materials.
Hidden drafts are omitted. Unmatched authored materials are explicitly identified
as materials without documented teaching dates rather than presented as taught
courses or dropped silently.

Shared `programmes` labels document programme/year equivalences and readable
pathways. Levels come from explicit record levels, those programme definitions,
legacy L1–L3/M1–M2 labels, or a matched course at the same institution. Unknown
levels remain blank; the Physics Agrégation preparation entry currently has no
documented level. Programme codes remain in the source metadata; their descriptions
and institutional names are not repeated for each course in the CV.

An optional `activity` field on a tracker record or its existing translation entry
classifies `course`, `project`, `internship` or `work_study`; untagged tracker courses
remain courses. Project/internship/work-study activities are distinct from programme
coordination responsibilities. The tracker takes precedence for academic years it
covers, with legacy records supplying earlier teaching. Consecutive academic years
are compressed; gaps stay explicit. Every included course/duty record retains an
internal source reference so validation can detect omissions or double counting.
Contact h/year is calculated from recorded CM + TD + TP, independently of EqTD
credits (the tracker declares the CM conversion coefficient). The range of observed
annual contact totals is shown when they vary; current/future academic years are
provisional. EqTD-only observations are explicitly labelled rather than substituted
for contact hours. Missing values are omitted; an asterisk marks incomplete annual
coverage. Unqualified legacy hours and nominal course-material durations are not
treated as annual contact hours. Load reductions, balances and leave are not printed.

The algorithms and C/programming records coexist in different semesters from
2024–2025 onward, so they remain distinct courses despite sharing materials.
Project/internship supervision uses shorter single-line entries; its administrative
credits are not presented as contact teaching time. Earlier teaching is summarized
by institution with a compact course/level list and the documented overall period.

Teaching tables use repeatable headers at column and institution levels and
unbreakable cells, keeping institution headings with their first row and preserving
intact rows across pages. No forced page breaks or page-count target are introduced.

Invited talks combine the same sources and date-precision rules as Activities.
Upcoming/future lectures remain excluded (including SampTA). Available slide and
recording links stay with their talk. Reviewing is grouped by venue and year,
merging duplicates; it is not presented as an editorial-board appointment.

## Local command and automated deployment

One-time setup (Python 3.9+; CI uses 3.12):

```sh
python3 -m pip install -r scripts/requirements/cv.txt
```

Generate both PDFs:

```sh
python3 scripts/build_cv.py
```

On Linux x86-64, the script downloads the pinned Typst release if needed and checks
its SHA-256 checksum. On another platform, install the exact version from
`cv/toolchain.json` on `PATH`, or set `TYPST_BIN`. No remote fonts or Typst packages
are needed. The PDF is written atomically to
`assets/cv/Jordan_Patracone_CV.pdf` and `assets/cv/Jordan_Patracone_Short_CV.pdf`;
`.cache/cv/` holds generated input and tooling. `--variant full` builds only the full
CV; `--variant short` builds only the short CV; `--data-only` exports the shared
input without compiling either PDF.

The existing `.github/workflows/jekyll.yml` builds the PDF before Jekyll on pushes
to master/main, pull requests and `workflow_dispatch`. Only a successful production
build on the default branch deploys. The PDF and website use the same revision and
Pages artifact. There are no generated-file commits or second deployment workflow.
About links to both PDF paths through `relative_url`, using outlined Full CV and
Short CV buttons with inline document icons. They open PDFs in a new browser tab
without forcing downloads. Their colours follow both site palettes and light/dark
modes.
GitHub Pages must use **GitHub Actions** as its source.

The CV sources, scripts, fonts and dependencies are excluded from public output.
`vendor` must stay excluded because CI installs gems under `vendor/bundle`, whose
example posts otherwise break the Jekyll build. The legacy, unlinked
`_bibliography/references.bib` is also excluded from the incompatible Scholar
converter; blog references continue to use `_data/bibliography.yml`.

## Verification and limits

```sh
python3 -m unittest discover -s tests -p test_cv.py -v
python3 scripts/check_cv.py
python3 scripts/check_cv.py --site-dir _site
```

The artifact check accepts `--baseurl /repository-name` for project sites. It
verifies identical generated/published PDFs, the About link, publication inventory,
local paper/course/slide link targets, source exclusions, content order, dates,
authors and venues. PDF checks also ensure intact entries, non-orphaned headings,
continuation headings, A4 pages and name/page footers. Use Poppler’s `pdftoppm` to
render and visually inspect every page after layout changes.

Both generated PDFs pass all nineteen data tests and PDF checks, including
publication summary totals, ranking breakdowns and exclusion of manuscripts.
Teaching tests cover complete source coverage, known aliases, distinct subjects sharing
materials, missing levels, future additions, academic-year gaps and unmatched
authored materials. A multi-page table stress check verifies repeated headers and
intact rows. A local production build checks delivery through About. Remote workflow execution and
public deployment are not triggered by these local edits. External rechecking was
limited by DNS/access failures; six records retain existing local PDF/website
fallbacks where a verified official record is unavailable. No unverified Scholar,
ORCID or HAL profile URL was added.
