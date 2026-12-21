# Initial publication enrichment report

Retrieval: 21 December 2026. Scope: all 42 publication records. Publication front matter was not modified.

## Current state: complete BibTeX, no citation counts

Citation counts and OpenAlex links have been removed from every publication list and individual page. Historical audit data remains local and is not used by the templates. The following earlier sections record the initial retrieval history, not the current display.

All **42 publication records now have a working BibTeX entry**:

| Source | Entries |
| --- | ---: |
| Existing valid entries, unchanged | 14 |
| Retrieved publisher, DOI-service or HAL exports | 17 |
| Minimal entries from existing metadata / author materials | 11 |

This update added 15 files: four verified HAL exports and eleven explicitly marked curated entries. All 36 pre-existing `.bib`/`.txt` files remain byte-for-byte unchanged. No author-maintained publication front matter was changed.

The new HAL exports are for GRETSI 2025 (`hal-05024738`), COLT Predictions and Uncertainty 2025 (`hal-05224472`), DiffSys 2025 (`hal-05343823`) and AXIOM 2026 (`hal-05806077`). Their titles, authors, years and venues match the individual records. COLT’s BibTeX uses the HAL author order (Chrétien before Alata); the page metadata stays unchanged.

Curated entries use known titles, authors, venues and years. They omit unverified DOI, pages, volume and publisher information. The TMLR author order follows the published PDF; the FMIA 2024 entry retains Jordan **Frecon**, as named on the original presentation. The two malformed CAp 2021 legacy entries were left unchanged; valid `.bib` files use the known information without the broken brace syntax.

| Curated entry ID | Basis |
| --- | --- |
| `2018_Frecon_J_p-icml_iglsbo` | [Author material](https://jordan-patracone.com/download/2018_Frecon_J_p-icml_iglsbo.pdf) |
| `2021_Frecon_J_p-CAp_adl` | `download/2021_Frecon_J_p-CAp_adl.txt` |
| `2021_Frecon_J_p-CAp_soowb` | `download/2021_Frecon_J_p-CAp_soowb.txt` |
| `2024_Girault_B_p-CAp_pinn` | `_publications/2024_Girault_B_p-CAp_pinn.md` |
| `2024_Mezidi_AR_p-CAp_bfno` | `_publications/2024_Mezidi_AR_p-CAp_bfno.md` |
| `2024_Mezidi_AR_w-ercoftac_bno` | `_publications/2024_Mezidi_AR_w-ercoftac_bno.md` |
| `2024_Mezidi_AR_w-fmia_bno` | [Author material](https://www.dataia.eu/sites/default/files/Pre%CC%81sentation-DATAIA.pdf) |
| `2025_Venturini_S_j-tmlr_mib` | [Author material](https://jordan-patracone.com/download/2025_Venturini_S_j-tmlr_mib.pdf) |
| `2026_Gao_B_p-iclr_hedgeDM` | `_publications/2026_Gao_B_p-iclr_hedgeDM.md` |
| `2026_Mitarchuk_V_preprint_gen` | `_publications/2026_Mitarchuk_V_preprint_gen.md` |
| `2026_Zouaoui_Z_w-optique-bfc_scattering` | `_publications/2026_Zouaoui_Z_w-optique-bfc_scattering.md` |

Workshop HAL links that identify differently titled conference papers were not reused as their BibTeX entries. No independent publication/acceptance record was found for the ICLR 2027 entry, so its title, venue and year remain those provided in the author-maintained metadata; no acceptance or additional bibliographic details were inferred.

The maintenance command is `python3 scripts/enrich_publications.py --bibtex-only --fill-from-metadata`. It preserves existing entries and historical counts, performs no OpenAlex requests, and records the source of each new BibTeX file. All 18 deterministic tests pass; the website is also checked with an isolated Jekyll render and browser interactions.

## Historical retrieval notes

## HAL preprint update

Following the revised request, HAL BibTeX is now allowed for preprints. Three entries were retrieved and validated against HAL metadata:

| Publication ID | HAL record | Export year |
| --- | --- | ---: |
| `2026_Chretien_S_preprint_tukeymom` | [Tukey-Median of Means-Gradients](https://hal.science/hal-05319256) | 2025 |
| `2026_Pinto_D_preprint_gibbs` | [Activation-Matched Gibbs Initialization](https://hal.science/hal-05789261) | 2026 |
| `2026_Pinto_D_preprint_lifty` | [Principled Backpropagation-Free Training](https://hal.science/hal-05624884) | 2026 |

The Tukey-Median citation retains HAL’s 2025 year; the page’s 2026 year is unchanged. No matching HAL record was found for `2026_Mitarchuk_V_preprint_gen` (The Metric Matters); no citation was invented. The [HAL API](https://api.hal.science/docs/search) supplies the original exports, including names and author order.

There are now **27 available BibTeX controls**: the original 24 plus these three HAL preprints. Published-paper source rules and OpenAlex matching are unchanged. The script supports the HAL exception on future runs; all 15 unit tests pass.

## Initial results, before the HAL exception

| Result | Count |
| --- | ---: |
| New official BibTeX files | 10 |
| Pre-existing citation files retained byte-for-byte | 23 |
| Valid existing entries used by the display | 14 |
| Available BibTeX controls after enrichment | 24 |
| Other records without a validated official export | 14 |
| Preprint-only records skipped for new BibTeX | 4 |
| OpenAlex matched works | 28 |
| Matched works with positive counts displayed | 22 |
| Matched works with zero citations, hidden | 6 |
| Ambiguous OpenAlex records, hidden | 2 |
| Unmatched OpenAlex records, hidden | 12 |

The 23 preserved files include stale, malformed or orphaned legacy files; those files remain on disk. Fourteen valid existing entries are used directly, alongside ten new `.bib` exports. This is not a claim that all legacy files were independently verified against a publisher: entries marked `existing_metadata` were checked against existing curated metadata when no official record was available.

## Retrieved BibTeX

| Publication ID | Official export/source |
| --- | --- |
| `2015_Spilka_J_p-embc_ifhrctssvmfs` | [Intrapartum Fetal Heart Rate Classification from Trajectory in Sparse SVM Feature Space](https://api.crossref.org/works/10.1109/embc.2015.7318861) |
| `2020_Frecon_J_p-icpr_ugrtmtl` | [Unveiling Groups of Related Tasks in Multi-Tasks Learning](https://api.crossref.org/works/10.1109/icpr48806.2021.9413274) |
| `2022_Frecon_J_p-icml_bnn` | [Bregman Neural Networks](https://proceedings.mlr.press/v162/frecon22a.html) |
| `2024_Girault_B_p-ecml_pinn` | [Approximation Error of Sobolev Regular Functions with tanh Neural Networks - Theoretical Impact on PINNs](https://link.springer.com/chapter/10.1007/978-3-031-70359-1_16) |
| `2024_Patracone_J_p-ecml_limans` | [Linear Modeling of the Adversarial Noise Space](https://link.springer.com/chapter/10.1007/978-3-031-70359-1_18) |
| `2024_Patracone_J_p-ecml_suap` | [A Theoretically Grounded Extension of Universal Attacks from the Attacker's Viewpoint](https://link.springer.com/chapter/10.1007/978-3-031-70359-1_17) |
| `2025_Chretien_S_p-gsi_ks` | [Using Signatures and Koopman operators to learn non-linear dynamics](https://link.springer.com/chapter/10.1007/978-3-032-03924-8_9) |
| `2025_Gao_B_p-neurips_coloke` | [Conformal Online Learning of Deep Koopman Linear Embeddings](https://proceedings.neurips.cc/paper_files/paper/2025/file/784fd5a46dfe303e5b51c8621b84cf3f-Bibtex-Conference.bib) |
| `2025_Mezidi_AR_p-icml_bno` | [A Bregman Proximal Viewpoint on Neural Operators](https://proceedings.mlr.press/v267/mezidi25a.html) |
| `2026_Mezidi_AR_p-icml_hybridprox` | [Proximal Splitting Methods for Hybrid Differentiable Models](https://proceedings.mlr.press/v306/mezidi26a.html) |

## Official BibTeX not retrieved

These entries were not replaced with HAL/arXiv citations or generated bibliographic fields. “Not retrieved” does not establish that no official record exists.

| Publication ID | Title | Finding |
| --- | --- | --- |
| `2018_Frecon_J_p-icml_iglsbo` | Inferring the group Lasso structure via bilevel optimization | No validated official export located. |
| `2021_Frecon_J_p-CAp_adl` | Adversarial Dictionary Learning | Legacy citation is incomplete, malformed or does not match; no validated official export located. |
| `2021_Frecon_J_p-CAp_soowb` | Smooth optimization of orthogonal wavelet basis | Legacy citation is incomplete, malformed or does not match; no validated official export located. |
| `2024_Girault_B_p-CAp_pinn` | Erreur d’approximation pour les fonctions Sobolev regulières avec des réseaux de neurones tanh - impact théorique sur les PINNs | No validated official export located. |
| `2024_Mezidi_AR_p-CAp_bfno` | Bregman Fourier Neural Operators | No validated official export located. |
| `2024_Mezidi_AR_w-ercoftac_bno` | Bregman Neural Operators for Predicting Fluid Dynamics | No validated official export located. |
| `2024_Mezidi_AR_w-fmia_bno` | A Bilevel Optimization Framework for Training Bregman Neural Operators | No validated official export located. |
| `2025_Gao_B_p-gretsi_koopman` | Apprentissage incrémental de l'opérateur de Koopman pour systèmes non-autonomes via prédiction conforme | No validated official export located. |
| `2025_Gao_B_w-colt_csouc` | When to Learn - Conformal Scores as Online Update Criteria | No validated official export located. |
| `2025_Mezidi_AR_w-diffsys_drhybrid` | Douglas-Rachford Splitting for Hybrid Differentiable Models | [Official OpenReview record](https://openreview.net/forum?id=98TUbfhYqy); export API returned HTTP 403/browser verification. |
| `2025_Venturini_S_j-tmlr_mib` | Relax and Penalize - a New Bilevel Approach to Mixed-Binary Hyperparameter Optimization | [Official OpenReview record](https://openreview.net/forum?id=A1R1cQ93Cb); export API returned HTTP 403/browser verification. |
| `2026_Gao_B_p-iclr_hedgeDM` | Cautious Adaptation under Persistent–Transient Ambiguity for Online Forecasting | No validated official export located. Curated venue year is 2027; no accepted official record verified. |
| `2026_Pinto_D_w-axiom_gibbs` | Beyond Gaussian Initialization - Activation-Induced Gibbs States for Critical and Width-Efficient Networks | [Official OpenReview record](https://openreview.net/forum?id=la30jCCN1h); export API returned HTTP 403/browser verification. |
| `2026_Zouaoui_Z_w-optique-bfc_scattering` | Solving the scattering problem by N coupled Fabry-Pérot resonators knowing QNM of single slabs | No validated official export located. |

## OpenAlex records requiring review

| Publication ID | Title | Finding |
| --- | --- | --- |
| `2016_Frecon_J_thesis_omasip` | Optimization methods for the analysis of scale invariant processes | No candidate passed the title/authors/year/venue checks. |
| `2018_Frecon_J_p-icml_iglsbo` | Inferring the group Lasso structure via bilevel optimization | No candidate passed the title/authors/year/venue checks. |
| `2021_Frecon_J_p-CAp_adl` | Adversarial Dictionary Learning | No candidate passed the title/authors/year/venue checks. |
| `2021_Frecon_J_p-CAp_soowb` | Smooth optimization of orthogonal wavelet basis | No candidate passed the title/authors/year/venue checks. |
| `2024_Girault_B_p-CAp_pinn` | Erreur d’approximation pour les fonctions Sobolev regulières avec des réseaux de neurones tanh - impact théorique sur les PINNs | No candidate passed the title/authors/year/venue checks. |
| `2024_Mezidi_AR_p-CAp_bfno` | Bregman Fourier Neural Operators | No candidate passed the title/authors/year/venue checks. |
| `2024_Mezidi_AR_w-ercoftac_bno` | Bregman Neural Operators for Predicting Fluid Dynamics | No candidate passed the title/authors/year/venue checks. |
| `2024_Mezidi_AR_w-fmia_bno` | A Bilevel Optimization Framework for Training Bregman Neural Operators | No candidate passed the title/authors/year/venue checks. |
| `2025_Gao_B_w-colt_csouc` | When to Learn - Conformal Scores as Online Update Criteria | No candidate passed the title/authors/year/venue checks. |
| `2025_Venturini_S_j-tmlr_mib` | Relax and Penalize - a New Bilevel Approach to Mixed-Binary Hyperparameter Optimization | Ambiguous: [candidate W6996153154](https://openalex.org/W6996153154); indexed year 2023, curated year 2025. No count assigned. |
| `2026_Gao_B_p-iclr_hedgeDM` | Cautious Adaptation under Persistent–Transient Ambiguity for Online Forecasting | No candidate passed the title/authors/year/venue checks. |
| `2026_Mitarchuk_V_preprint_gen` | The Metric Matters: Certifying Generative Models with Validation and PAC-Bayes Bounds | No candidate passed the title/authors/year/venue checks. |
| `2026_Pinto_D_w-axiom_gibbs` | Beyond Gaussian Initialization - Activation-Induced Gibbs States for Critical and Width-Efficient Networks | Ambiguous: [candidate W7223080032](https://openalex.org/W7223080032); indexed year missing, curated year 2026. No count assigned. |
| `2026_Zouaoui_Z_w-optique-bfc_scattering` | Solving the scattering problem by N coupled Fabry-Pérot resonators knowing QNM of single slabs | No candidate passed the title/authors/year/venue checks. |

The TMLR candidate is a 2023 repository version, whereas the site lists the 2025 journal publication. The AXIOM candidate has no indexed year. Neither is silently treated as a verified final publication.

## Indexed repository versions

For the following formally published works, OpenAlex provided only a unique exact-title, same-author, same-year repository record. Its count is used individually, with an explicit manifest note. It is not added to another version. This uses OpenAlex metadata; no BibTeX was fetched from the repository.

| Publication ID | OpenAlex work | Citation count |
| --- | --- | ---: |
| `2014_Frecon_J_p-eusipco_hbvshpstvsd` | [W2295558268](https://openalex.org/W2295558268) | 2 |
| `2015_Frecon_J_p-gretsi_vtmdcsm` | [W2609882145](https://openalex.org/W2609882145) | 0 |
| `2017_Frecon_J_p-gretsi_sprp` | [W2896955158](https://openalex.org/W2896955158) | 1 |
| `2025_Gao_B_p-gretsi_koopman` | [W4415024586](https://openalex.org/W4415024586) | 1 |
| `2025_Mezidi_AR_w-diffsys_drhybrid` | [W7103911203](https://openalex.org/W7103911203) | 0 |

## Bibliographic differences retained for review

- COLoKe: the [NeurIPS export](https://proceedings.neurips.cc/paper_files/paper/2025/file/784fd5a46dfe303e5b51c8621b84cf3f-Bibtex-Conference.bib) lists pages 83470–83495, while the [Crossref deposit](https://api.crossref.org/works/10.52202/085713-2799) lists 93066–93091. The publisher range is used, following the requested priority. The export’s author order is Gao, Patracone, Chrétien, Alata; the curated page order remains unchanged.
- The [GSI proceedings chapter](https://link.springer.com/chapter/10.1007/978-3-032-03924-8_9) has publication year 2026; the site retains the 2025 event year.
- The [ICPR DOI record](https://doi.org/10.1109/ICPR48806.2021.9413274) has publication year 2021; the site retains the 2020 event year.
- The [2017 ICASSP DOI record](https://doi.org/10.1109/ICASSP.2017.7952875) has a different published title. The verified alias is stored in `publication_sources.yml`; the existing valid citation is retained.

## Validation and limits

- Existing citation file bytes were compared with Git HEAD; all 23 pre-existing files are unchanged.
- Repeated offline runs preserve generated file content and modification times.
- All 13 deterministic unit tests and an isolated Jekyll render pass. The render uses the project layouts, Liquid and Sass, with only the redirect plugin; it is not the full deployment workflow.
- Browser checks exercise local BibTeX loading, citation links, filters, individual pages and related lists, and check responsive widths and both appearance palettes. No visitor API calls are introduced.
- No weekly synchronization workflow was added. Review the unresolved records before enabling automation.
