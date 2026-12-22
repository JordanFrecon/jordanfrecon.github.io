# Publications on the homepage

To feature a paper under **Selected publications**, add a YAML boolean to its
existing `_publications/*.md` front matter:

```yaml
selected: true
```

Remove the field or set `selected: false` to stop featuring it. `True` is also
accepted as a YAML boolean; do not quote the value.

The homepage automatically shows selected papers between the research introduction
and Latest News, using the shared compact publication list and its existing
year/ranking order. Titles, authors, venues, Article links, Abstract and BibTeX
actions all come from the same publication record. To add a homepage thumbnail,
set `image: true` and provide `images/publications/<publication-id>.png`, matching
the publication's filename exactly (including case). Optionally set `image_alt`
for a descriptive text alternative; the title is used otherwise. Images preserve
their proportions, appear beside the entry on desktop and above it on mobile.
Papers without an enabled, existing image keep the compact text-only layout.
Thumbnails are enabled only for the homepage selection; the Publications catalogue
and Related Publications lists remain text-only. There are no search controls,
year headings or displayed grants metadata in this section.
The section is hidden when no papers are selected. **See all publications** links
to the complete catalogue, which continues to include every paper.
