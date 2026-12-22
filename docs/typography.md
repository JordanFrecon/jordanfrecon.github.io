# Heading capitalization

Use sentence case for website headings, subsections, course labels, research
themes and CV headings: capitalize the first word, proper nouns and acronyms.
Examples: “Latest news”, “Related publications”, “Structured neural architectures”,
“Physics-informed machine learning” and “PhD students”.

Keep publication titles, official project names, institutional names and other
proper names in their original capitalization. Retain names such as Inria, LabHC,
Python, NumPy, Bregman, Koopman, ICML, MSc and CV. Do not apply a blanket CSS
text transformation or a lowercasing filter to headings.

Edit the authoritative text rather than copying a second set of labels:

- `_research/*.md`: theme names shared by Research, People and both CVs. Keep
  filenames, keywords, IDs and URLs stable when changing display capitalization.
- `_courses/*.md`: course titles, subsection headings and material labels.
- `_data/teaching_load_translations.yml`: printed English/French teaching labels;
  preserve tracker keys and originally English course-language flags.
- `_data/profile.yml` and `_data/timeline.yml`: professional and career labels.
- Page/layout/include sources: navigation and section headings.
- `scripts/build_cv.py`, `cv/cv.typ` and `cv/short.typ`: CV-only section/group labels.

Both CVs consume the shared research, career and teaching labels automatically.
