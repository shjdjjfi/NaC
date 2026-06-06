# Data build report

## Data sources used
Public source preparation attempted.

- c40: https://github.com/CET-UiB/C40-Procedural-Justice.git -> `data/raw/c40_procedural_justice/C40-Procedural-Justice` (updated)
- gudd: https://github.com/zimmermaps/urban_demography.git -> `data/raw/gudd/urban_demography` (updated)

Health adaptation source requires manual placement unless a public direct download is added.

No repository clone failures recorded.

## Health adaptation cleaning
Read 0 public health adaptation file(s). Output rows: 0. If zero rows, place a legitimate public source file in `data/raw/health_adaptation/`. Missing variables are NA, not fabricated.

## C40 procedural justice cleaning
Searched `/workspace/NaC/data/raw/c40_procedural_justice` and read 2 usable public table(s). Output rows: 132. Only public derived variables/regression files are used; restricted paragraphs are not required or redistributed.

## GUDD cleaning
Searched `/workspace/NaC/data/raw/gudd`. Read 0 usable Python-readable data table(s); found 0 RDS file(s). Output city-year rows: 0; plan-year feature rows: 0. RDS files require R conversion if they contain the public GUDD data not otherwise available.

## City matching procedure
Built crosswalk from 0 health cities, 66 C40 cities, and 0 GUDD cities. Matching never crosses ISO3 countries. Manual-review rows: 0.

## Final merge
Merged dataset rows: 0. C40 matches: 0; GUDD matches: 0.

## Validation and final report
### 1. Data sources used
See README and download script. C40 and GUDD public GitHub repositories are supported. Health adaptation data must be added if no public direct source is available.

### 2. Files successfully downloaded/read
See preceding script-generated sections in this report and source_file columns.

### 3. Files unavailable and required manual download
Health adaptation source may require manual download into `data/raw/health_adaptation/`.

### 4. License / redistribution notes
Raw files are not committed by default where licensing is unclear. Do not redistribute restricted C40 paragraph text.

### 5. Cleaning rules
City names are normalized with unidecode, lowercase, and punctuation stripping for matching only. Missing unavailable variables remain NA.

### 6. City matching procedure
Exact ISO3 + normalized city first, then within-country token-sort fuzzy matching with high-confidence and manual-review thresholds.

### 7. Merge rates
metric,count,percentage,details
health_rows_total,0,,health source unavailable or empty


### 8. Unmatched cities
See `merge_diagnostics.csv` metric `unmatched_city_plans`.

### 9. Manual review list
See `city_crosswalk.csv` rows where `manual_review_required` is true.

### 10. Final schema
Final CSV exists with required columns but contains zero rows because the health base source is unavailable.

### 11. Known limitations

- The expected health adaptation sample is small (around 55 city plans), so inference will be fragile.
- C40 selected policy paragraphs may be confidential/available only upon request; this pipeline uses only public derived variables.
- GUDD covers 2000–2020. Plan years after 2020 use pre-plan 2018–2020 demographic context, not observed 2021–2024 values.
- City boundaries can differ across climate plans, C40 city definitions, and GUDD static/dynamic urban boundaries.
- City-name matching is conservative and flags fuzzy matches requiring manual review.
- Raw data licensing/redistribution may be unclear; raw cloned repositories are ignored by git and should be reviewed before sharing.


### 12. Recommended next steps before analysis
Obtain/verify the health adaptation coding file, review data licenses, inspect fuzzy matches manually, and compare static versus dynamic boundary GUDD variants.

Validation errors: none

