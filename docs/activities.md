# Activities page

`pages/activities.html` publishes `/activities/` and appears as Activities in the main navigation.

Sources:

- `_data/invited_talks.yaml`: invited talks and seminars. Dates use `YYYY-MM-DD` for known days or `YYYY-MM` when only the month is known; omit the date when only the year is known. Add optional `url`, `url_label`, `slides` and `recording` links. Future years are labelled Upcoming.
- `_data/presentations.yaml`: other documented workshop talks, including the 2019 IIT–RIKEN talk and the 2026 MLDS/DEDS presentation recovered from News. These are separate from invited talks.
- `_publications/` and `_data/venues.yml`: co-authored workshop contributions, plus publications with slide or video metadata. The latest three calendar years of workshop papers are shown initially; earlier contributions are expandable.
- `_data/scientific_animation.yaml`: event organization and session-chair roles. `years` is an array.
- `_data/reviews.yaml`: reviewing roles by venue and year. Identical duplicate records are suppressed in the rendered page. Reviewing is labelled as such; it is not presented as an editorial-board appointment.
- `_data/responsibilities.yaml`: research responsibilities and committees. Set `ongoing: true` for a role shown as continuing to the present.
- `_data/dissemination.yaml`: scientific outreach.

The shared publication catalogue gains Slides and Recording links only when called with `show_media=true`. Other publication lists keep their existing actions. Local slide links are shown only when the corresponding file exists. No recording embeds or publication thumbnails are added.

Event links were checked against the existing news records and, on 20 December 2026, the official [WLDS programme](https://sites.google.com/kyoto-u.ac.jp/wlds2026/home), [PIML Day](https://pimlday26.sciencesconf.org/), [Time Series Analysis and Deep Learning event](https://www.univ-st-etienne.fr/fr/icj/actualites-icj/actualites-2025-2026/time-series-analysis-and-deep-learning.html), [POPILSS](https://popils-day.github.io/) and [GDR IASIS meeting](https://gdr-iasis.cnrs.fr/reunions/bilevel-optimization-and-hyperparameter-learning/). News announcement dates are not treated as actual talk dates.
