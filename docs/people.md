# People page

`pages/people.html` is the People page at `/people/`, with separate `Supervision` and `Research Network` sections. Teaching links to it instead of repeating the supervision lists. The network's data, map, filters and missing affiliations are documented in [research-network.md](research-network.md).

Two shortcuts immediately below the People heading link to `#supervision` and `#research-network`, using the same spacing and typography as the Activities shortcuts.

People are maintained in `_data/students.yml`. Researchers use `status: current` or `status: past`; research internships remain a separate collapsible list. Keep the existing student IDs, since publications use them in `supervised_authors`.

Optional metadata:

- `research_themes`: research-theme keywords, displayed as small muted text links separated by dots, below the publication summary. The network uses the same understated theme links.
- `next_position`: a verified subsequent position for former researchers, displayed as plain text.
- `research_topics`, `profile_url` and `profile_label`: retained for future use, but not displayed. Research descriptions, thesis titles and research-profile links are omitted from the supervision lists.
- `next_position_url`: retained as the source for verifying a subsequent position.

Compact publication counts and venue highlights are derived from `supervised_authors`. They precede the themes so publication outcomes are easier to scan; venue links retain the shared A*/A and Q1/Q2 ranking styles. People does not display full Related Publications lists. Photos are intentionally omitted.

External profile checks, 20 December 2026:

- [MALICE team](https://labhc-malice.github.io/team/): current researchers and former postdoc classification, consistent with the site's existing records.
- [Diego Pinto-Suárez's HAL profile](https://cv.hal.science/diego-pinto-suarez).
- [Abdel-Rahim Mezidi's institutional research profile](https://manutech-sleight.com/research-innovation/sleight-s-research-projects/abdel-rahim-mezidi-365756.kjsp).
- [Volodimir Mitarchuk's research profile](https://github.com/23Vladymir57): subsequent postdoc position at LITIS, INSA Rouen Normandie.
