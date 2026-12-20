# Research Network

The network is the second section of `/people/`, below Supervision. It uses the site's typography, research bubbles, publication controls and green/blue light/dark palette variables. No publication or supervision source files are modified.

## Data and maintenance

- `_data/collaborators.yml`: stable researcher IDs, author-name aliases, manually confirmed `active` flags, verified institution IDs, professional webpages, and optional research/grant associations. The initial eight active collaborators were explicitly supplied by Jordan on 20 December 2026: Saverio Salzo, Massimiliano Pontil, Vladimir Kostić, Gilles Gasso, Stéphane Canu, Isao Ishikawa, Stéphane Chrétien and Anis Fradi. Active status is never inferred from publication dates or supervision status.
- `_data/institutions.yml`: one record per institution, official website, city/country and verified city-centre coordinates. Several collaborators reference the same institution. Coordinates are geographic reference points, not campus addresses.
- `_data/research_network.yml`: home institution, institutions excluded from the displayed network, and aliases for Jordan Frécon / Jordan Patracone. Update the aliases when another spelling occurs in publication authors. LabHC is excluded from all four network views, including collaborator lists and counts; its home marker remains the geographic reference point. All co-author metadata and publication records remain available to the rest of the website.
- A collaborator with `student_id` reuses their name, author aliases, themes and existing professional-profile URL from `_data/students.yml`. No duplicate student biography is maintained.
- `_includes/people/network-data.html` serializes the live Jekyll collections. Publication titles, years, URLs, authors, research themes and grants are never copied into another catalogue. Theme names/URLs come from `site.research`; project names/URLs come from `site.grants`.
- `assets/js/research-network-model.js` resolves aliases into researcher IDs and computes all four views. Unregistered co-authors remain visible under **Affiliation to confirm**, without invented full names or locations. The metadata checker reports their unresolved aliases.
- `assets/js/research-network.js` handles the compact list, expandable publication links and the single SVG map. `_includes/people/research-network.html` and `_sass/_research-network.scss` contain its markup and styles.

Add a collaborator by adding an ID, `name`, `author_names`, `active: true/false`, and, when verified, `institution` and `website`. `research_themes` contains existing research keywords, and `grants` contains existing grant filenames without `.md`. Theme/grant references are also derived from each researcher's joint publications; optional manual values support ongoing work without publications. Manual project associations are not inferred from a researcher's institution.

An optional `affiliation_history` array supports verified former affiliations using an institution ID and inclusive `from` / `to` years. Historical views attribute papers in those years to that institution, falling back to the latest verified institution otherwise. Active collaborations always use the latest verified institution. A researcher may therefore appear under more than one historical institution; the overall researcher and publication totals still count them only once. Avoid assigning ambiguous transition years without evidence. Salzo's IIT affiliation in the 2021 CAp paper is confirmed by its local PDF.

## Windows and counts

**Active collaborations** is the initial view and includes the manually confirmed people even without papers. Its publication counts cover all listed joint work; all active connections have the same thickness.

**Last 5 years** includes the current calendar year and four preceding years; **Last 10 years** includes it and nine preceding years. The browser's current calendar year determines the boundaries, rather than a stored date or build year. Publicly listed forthcoming conference/journal/workshop records are included, even beyond the current year. Drafts, submitted records and `type: unpublished` records are excluded. Explicit `status: accepted` / `forthcoming` is also supported. A future preprint is excluded unless explicitly accepted/forthcoming. Existing preprints remain part of the network.

Counts represent unique entries in the site's publication database. Distinct workshop and conference entries remain separate, consistent with the site's publication counts. Duplicate author aliases or multiple co-authors at one institution cannot duplicate that institution's paper count. A joint paper spanning several institutions counts once in the overall total and once for each relevant institution.

Network totals cover the displayed external collaborations. A paper with both external and LabHC co-authors still counts once; a paper with only excluded LabHC co-authors does not contribute to this network's counts. Supervision and the Publications page retain their complete data.

## Publication-time affiliations confirmed by Jordan

For these four collaborators, use the affiliation at the time of our joint publications, as explicitly confirmed by Jordan on 20 December 2026:

| Researcher | Institution | Joint publication years | Joint publications |
| --- | --- | --- | --- |
| Lucas Anquetil | LITIS | 2021, 2024 | 2 |
| Yuan Liu | LITIS | 2024 | 1 |
| Roberto F. Leonarduzzi | ENS de Lyon | 2015, 2017 | 3 |
| Jiří Spilka | ENS de Lyon | 2015, 2017 | 3 |

These are stored in `affiliation_history`, covering the existing joint publication years, without asserting a current affiliation. They now appear in their respective institution lists and map markers in the relevant historical filters. No existing co-author or active collaborator is missing a location. If a new paper falls outside these documented years and no newer affiliation is provided, the researcher remains visible under **Affiliation to confirm** for that paper.

Vladimir Kostić is placed at the **University of Novi Sad**, confirmed by its [institutional profile](https://matematika.pmf.uns.ac.rs/en/about-us/people/vkostic/) and the [current CSML affiliated-researcher profile](https://csml-iit-ucl.github.io/csml-website/people/vladimir-kostic/). Older personal/DYNAMO material describes an IIT research position; IIT's directory now marks him as a former colleague. The preferred institution can be changed without changing his stable ID.

## Verification sources

Individual collaborator records retain their verification source and date. The main sources are:

- [MALICE team](https://labhc-malice.github.io/team/) for LabHC collaborators and supervised researchers; [LabHC 2026 organization chart](https://laboratoirehubertcurien.univ-st-etienne.fr/_attachment/organization-chart-article-2/Organigramme-LabHC_d%C3%A9taill%C3%A9_MARS%202026.pdf?download=true) for the optics group.
- [Sapienza's Salzo profile](https://www.corsodrupal.uniroma1.it/users/saverio_salzo), [IIT's Pontil profile](https://www.iit.it/it/people-profile/-/people/massimiliano-pontil), [LITIS permanent members](https://www.litislab.fr/personnel/groupe/permanents-insa), [ERIC members](https://eric.univ-lyon2.fr/weberic/?page_id=2185), and [Kyoto's Ishikawa profile](https://kdb.iimc.kyoto-u.ac.jp/profile/en.489558c3cb98012e.html).
- [DYNAMO participants](https://inria-dynamo.github.io/people/) verifies the Salzo/Pontil/Kostić funded collaboration.
- Personal or institutional professional pages linked in the remaining metadata verify the historical co-authors' latest documented affiliations. Former affiliations are used only when their dates are documented.

Live HTTP checks found several stale personal URLs. Salzo now links to his working Sapienza course-catalogue profile, Kostić to Novi Sad's institutional profile, and Fukuda to NII's faculty profile. Jaffard's name remains unlinked because his personal/laboratory endpoints currently present certificate errors; the institution links to UPEC's working laboratory page. Verification-source URLs are retained as provenance even when the displayed professional link changes.

## Map assets and accessibility

All geographic assets and JavaScript are served locally. No API key, map tiles, tracking service, external runtime requests or new Jekyll plugin is required. D3 Array 3.2.4 (17 KB) and D3 Geo 3.1.1 (36 KB) are the only new libraries; their ISC licenses are included in `assets/vendor/d3/`. The simplified Natural Earth country geometry is 233 KB uncompressed. Asset sources and attribution are in `assets/geo/README.md`.

`assets/**` is explicitly excluded from navigation generation in `_config.yml`, including HTML pages generated from asset README files by GitHub Pages.

Connections use bounded square-root thickness for historical counts. Home is a diamond; institutions are circular markers. Nearby markers are separated in screen space, with dotted leaders to their true city positions. This never changes stored coordinates. There are no arrowheads or animations.

Mouse wheel scrolling and normal touch scrolling are left to the page. Panning is opt-in via **Move map**; buttons and keyboard arrows, +/− and Home/0 provide alternatives. Institution markers are keyboard buttons with accessible labels and tooltips. Selecting one highlights its curve and focuses the corresponding list entry; the unboxed pin icon beside the city/country works in the other direction, with an accessible label and native tooltip. Filters reset the view to the selected network's extent. Tooltips use the current theme variables. The home marker has no permanent city-name label.

The visible map-instruction paragraph has been removed. Keyboard instructions remain in the SVG's accessible description.

The network introduction and affiliation explanation are omitted from the page. Institution entries show their location, researchers, themes and funded projects without collaborator/publication totals; map tooltips also omit these totals. Per-researcher publication links and the overall filter summary remain available.

The collaborator list and filters work independently if the map asset/library fails. Without JavaScript, the active collaborators and their institutions remain listed in a `noscript` fallback.

## Checks

```sh
python3 scripts/check_research_network.py
node tests/research-network.test.cjs
```

The Python checker independently recomputes person/institution publication sets from source front matter and compares them with the browser model. It also checks aliases, references, coordinate ranges and missing affiliations. The Node tests cover calendar boundaries, future accepted records, draft exclusion, unpublished active collaborators, missing affiliations, student reuse, institutional deduplication, historical moves and ambiguous aliases.
