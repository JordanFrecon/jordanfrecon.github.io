# Teaching-load page

The public page lives at `/teaching-load/` and is linked at the end of Teaching Experience. It is excluded from the navigation bar.

To refresh the yearly data from the local tracker, run from the website repository:

```bash
python scripts/import_teaching_load.py /path/to/enseignement
```

The import requires PyYAML. It reads `src/data/*.yaml` and `src/name_map.yaml`, and writes `_data/teaching_load.yml`. It does not modify the tracker.

Only course titles, programmes, hours, institutional duties and aggregate load reductions are imported. Student-level details and the reasons for load reductions are omitted from the public data itself.

Totals are calculated during the Jekyll build using the tracker's conversion: `EqTD = 1.5 × CM + TD + TP`. The annual reference is 192 EqTD hours. Current and future academic years are labelled provisional. JavaScript provides the year selector; without JavaScript, all years remain readable.

Course names and institutional duties are displayed in English by default. The page's EN/FR switch changes only course names and remembers the selection for this page. Courses originally named in English stay in English in both views (marked `source_language: en` in the translations file). Institutional duties, programme information and the rest of the interface stay in English.

Translations are maintained separately in `_data/teaching_load_translations.yml`, keyed by the tracker titles. Importing updated hours preserves them. Add entries here when introducing new courses or duties; both language variants retain the same hours and totals.
