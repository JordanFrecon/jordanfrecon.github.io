# Teaching page

`pages/teaching.html` presents Teaching, a reverse chronological experience
timeline, the annual workload link, and authored Courses ordered by academic level.
It matches the About timeline's structure and reuses its theme/logo styling, with
its own renderer in `_includes/teaching/`. About's page, template and career data
remain unchanged.

The experience timeline consumes `_data/generated_teaching.json`, a generated
public projection of the CV's teaching groups. This text snapshot is versioned so
a fresh Jekyll checkout can render the page. Do not edit it manually. Refresh it
without compiling a PDF with:

```sh
python3 scripts/build_cv.py --data-only
```

The existing full/short CV build also refreshes this snapshot before Jekyll runs in
GitHub Actions. No additional deployment workflow or generated-file commits run
in CI.

Authoritative sources remain:

- `_data/timeline.yml`: appointment titles, dates, institutions and logos, read
  without modification.
- `_data/teaching_timeline.yml`: Teaching-only references linking tracker components
  or legacy institution keys to existing career IDs. These add only teaching context
  already documented on the old page, without duplicating dates or course lists.
- `_data/teaching_load.yml`, `_data/teaching.yml` and
  `_data/teaching_load_translations.yml`: teaching periods, subjects, levels,
  supervision and pedagogical responsibilities, grouped by the existing CV code.
- `_courses/*.md`: authored materials and their documented levels. Hidden drafts
  are omitted. These are distinct from the complete list of courses taught.

The current teaching entry starts in 2022 using the grouped associate-professor
appointment. INSA's teaching period is 2021–2022; its separately displayed
postdoctoral appointment spans 2020–2022. The doctoral teaching period at ENS de
Lyon and Université Claude Bernard Lyon 1 is 2013–2016. Intermittent academic years
remain separate intervals rather than being presented as continuous teaching.
Institutional artwork reuses UJM, LITIS and ENS de Lyon assets, including the
About timeline's dark-mode filters. Teaching-load balances, reductions and private
administrative details are not exported into the timeline.

MATh.en.JEANS is consolidated in the existing `_data/dissemination.yaml` entry.
Its detailed text appears once in Activities → Scientific outreach at
`/activities/#math-en-jeans`. The old `/courses/#math-en-jeans` fragment redirects
there. The record's action links to the official organization website.
