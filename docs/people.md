# People page

`pages/people.html` is the dedicated research-supervision page at `/people/`. Teaching links to it instead of repeating the supervision lists.

People are maintained in `_data/students.yml`. Researchers use `status: current` or `status: past`; research internships remain a separate collapsible list. Keep the existing student IDs, since publications use them in `supervised_authors`.

Optional metadata:

- `research_topics`: a short description rather than the full thesis title.
- `research_projects`: project keywords, linking to the corresponding research themes.
- `profile_url` and `profile_label`: a verified personal or institutional profile.
- `next_position` and `next_position_url`: a verified subsequent position for former researchers.

Publication summaries and Related Publications are derived from `supervised_authors`. Related lists have no search controls, year headings, explanatory supervision note or thumbnails. Photos are intentionally omitted.

External profile checks, 20 December 2026:

- [MALICE team](https://labhc-malice.github.io/team/): current researchers and former postdoc classification, consistent with the site's existing records.
- [Diego Pinto-Suárez's HAL profile](https://cv.hal.science/diego-pinto-suarez).
- [Abdel-Rahim Mezidi's institutional research profile](https://manutech-sleight.com/research-innovation/sleight-s-research-projects/abdel-rahim-mezidi-365756.kjsp).
- [Volodimir Mitarchuk's research profile](https://github.com/23Vladymir57): subsequent postdoc position at LITIS, INSA Rouen Normandie.
