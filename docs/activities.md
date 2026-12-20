# Activities page

`pages/activities.html` publishes `/activities/` and appears as Activities in the main navigation.

Sources:

- `_data/invited_talks.yaml` and `_data/presentations.yaml`: combined into one **Invited lectures** list, grouped by year with the newest first. Dates use `YYYY-MM-DD` for known days or `YYYY-MM` when only the month is known; omit the date when only the year is known. Dated lectures are sorted newest first within each year, followed by entries with no known date. Optional `url`, `url_label`, `slides` and `recording` links are supported. Entries marked `status: upcoming`, future-year entries and future-dated lectures are hidden. SampTA remains in the source as upcoming until its occurrence is confirmed.
- `_data/scientific_animation.yaml`: event organization and session-chair roles. `years` is an array.
- `_data/reviews.yaml`: reviewing roles, summarized in three lines for conferences (including explicitly named workshops), journals and funding agencies. Entries use `Venue’YY`, with optional `short_name` labels and full names on hover. Repeated venue/year pairs are merged. Reviewing is labelled as such; it is not presented as an editorial-board appointment.
- `_data/responsibilities.yaml`: research responsibilities and committees. Set `ongoing: true` for a role shown as continuing to the present.
- `_data/dissemination.yaml`: scientific outreach.

Slide and recording links belong to the corresponding talk entries. Activities does not display co-authored publication lists or a separate slides/recordings section.

Event links were checked against the existing news records and, on 20 December 2026, the official [WLDS programme](https://sites.google.com/kyoto-u.ac.jp/wlds2026/home), [PIML Day](https://pimlday26.sciencesconf.org/), [Time Series Analysis and Deep Learning event](https://www.univ-st-etienne.fr/fr/icj/actualites-icj/actualites-2025-2026/time-series-analysis-and-deep-learning.html), [POPILSS](https://popils-day.github.io/) and [GDR IASIS meeting](https://gdr-iasis.cnrs.fr/reunions/bilevel-optimization-and-hyperparameter-learning/). News announcement dates are not treated as actual talk dates.
