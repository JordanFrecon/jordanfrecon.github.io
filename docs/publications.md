# Publications on the homepage

The homepage introduction uses a centered two-column profile at 80% of the normal
content width, increasing to 90% on smaller desktops and 100% on tablets/mobile.
The portrait and identity use centered, content-sized columns, vertically centered
against each other. Larger institutional logos form a centered horizontal row at the
bottom of the homepage, after Open positions and above the global footer, scaling
down proportionally on narrow screens. Mobile stacks portrait and identity with
centered text, showing each affiliation on its own line
without separator dots. Desktop retains two affiliation lines. Logos
come from the current appointment in `_data/timeline.yml`, including institutional
links and light/dark variants. Below the profile, the full-width research introduction
includes a leadership sentence linking to the MONALISA and DYNAMO grant records.
The profile's professional link row pairs each label with a small decorative inline
SVG icon, using the active blue/green accent in both colour themes.
Blue is the default accent; saved blue/green preferences are
respected independently of light/dark mode. Links wrap naturally on narrow screens. The row uses the short-CV
path from `_data/profile.yml` and Google Scholar, GitHub and email from
`_config.yml`'s `author` fields. `author.google_scholar` accepts a full HTTPS profile
URL or a Scholar user ID. Missing account fields are omitted rather than replaced
with guessed profile links. The CV link opens the short PDF in a new tab; the full
CV remains available on About.

To feature a paper under **Selected publications**, add a YAML boolean to its
existing `_publications/*.md` front matter:

```yaml
selected: true
tldr: >-
  Explain the paper's goal in one or two short sentences.
```

Remove the field or set `selected: false` to stop featuring it. `True` is also
accepted as a YAML boolean; do not quote the value.

The homepage automatically shows selected papers between the research introduction
and Latest News, using a compact homepage layout and the catalogue's existing
year/ranking order. Each entry shows its linked title, authors, a prominent
acronym/year badge (for example ICML’26), and its `tldr` text. Venue acronyms come
from `_data/venues.yml`; years come from the paper. Keep TLDRs to two sentences at
most; they appear only on the homepage. There are no action links, expandable
panels, full venue labels, rank badges or catalogue shortcut in this section.
To add a homepage thumbnail,
set `image: true` and provide `images/publications/<publication-id>.png`, matching
the publication's filename exactly (including case). Optionally set `image_alt`
for a descriptive text alternative; the title is used otherwise. Images preserve
their proportions, appear beside the entry on desktop and above it on mobile.
Papers without an enabled, existing image keep the compact text-only layout.
Thumbnails are enabled only for the homepage selection; the Publications catalogue
and Related Publications lists remain text-only. There are no search controls,
year headings or displayed grants metadata in this section.
Homepage rows use compact text spacing and small, proportionate thumbnails.
The section is hidden when no papers are selected. The Publications page continues
to include every paper with its full metadata and actions.

## Figures on article pages

Individual publication pages display the same enabled image above the abstract.
Both locations resolve `image: true` to `images/publications/<publication-id>.png`
through the shared `publications/resolve-image.html` include. Missing or disabled
images produce no empty figure. Article figures are centered on a white surface,
scale down on narrow screens and preserve their proportions in both colour themes.
