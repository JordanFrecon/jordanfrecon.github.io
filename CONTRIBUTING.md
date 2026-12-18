Publications use the shared venue registry in `_data/venues.yml`.

For example, a paper's front matter can contain:

```yaml
publication: icml
year: 2026
```

The full venue name, acronym and publication type are filled in automatically.
You can omit `type`; an explicit `type` overrides the venue's default. Existing
full-text venue names with an explicit type also remain supported.

To add a venue, choose a lowercase key and provide its name and type:

```yaml
example-conference:
  name: Example Conference
  acronym: EXAMPLE
  type: conference
```

Supported types are `conference`, `journal`, `workshop`, `preprint`, `thesis`
and `unpublished`. Give each workshop its own key, even when it is associated
with a ranked conference.

An optional `ranking` block contains `system`, `year`, `rank` and `url`.
For journals, also provide `category`, since quartiles depend on subject area.
Quote ranks such as `"A*"`. Use an authoritative source and its actual edition;
omit `rank` for unverified or non-letter classifications.

The registry currently uses ICORE 2026 for conference ranks and SCImago SJR 2025
for journal quartiles. These are venue-level snapshots, not rankings for the
paper's publication year. Source links and editions appear in each badge's
tooltip and accessible label. Refresh the registry when a new edition is
verified; builds do not fetch ranking data from external services.

A* conferences and Q1 journals have gold badges; A conferences and Q2 journals
have blue badges. Other ranks use a neutral badge. Badges follow the venue name and use the label `Rank`
for both conferences and journals (for example, `Rank A*` or `Rank Q1`).
The system and edition remain in the tooltip and accessible label.
The same venue information appears on Publications,
Related Publications, and individual publication pages. Grant metadata stays
hidden from publication lists.

Supervised authors are linked explicitly to papers using stable person IDs from
`_data/students.yml`:

```yaml
supervised_authors:
  - abdel-rahim-mezidi
  - ben-gao
```

Use the same `id` for every supervision entry belonging to one person. For
example, Mezidi's internship and PhD entries share `abdel-rahim-mezidi`.
Each student record has `author_names` for the exact abbreviated or alternative
spellings used in publication author lists; its full `name` also matches.

Only authors explicitly listed in `supervised_authors` and matching a student
name or alias receive a dotted underline. Their tooltip and screen-reader text
explain the supervision relationship. Other co-authors keep their usual styling,
and J. Patracone / J. Frecon stay bold. The same renderer is used by the main
list, related lists and publication detail pages.

Omit `supervised_authors` when there are none; its default is an empty array.
Teaching uses these IDs to compute publication summaries for PhD students and
postdocs. Each linked publication entry counts once per person, including papers
with several supervised co-authors. Conference and journal counts include linked
venue/year highlights; workshop papers, preprints and other listed works remain
separate. Venue types and rank colors come from the shared registry. Internships
remain a simple list without publication metrics, even when the same person also
has a PhD entry.

Counts describe entries listed on this site. Different versions or presentations
of a work remain separate entries within their respective publication types;
there is no combined total mixing preprints with published papers. Highlights use
the publication's `year` and link to its detail page. No counts are maintained by
hand.
