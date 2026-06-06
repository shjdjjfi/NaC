# Whose health is written into city climate plans?

This repository builds a reproducible city-plan-level dataset for studying whether rapidly changing urban populations receive more holistic health adaptation in city climate plans, and whether procedural justice mediates that relationship.

## Unit and final key

One row is one city climate plan. The intended merge key is:

`canonical_city + country/iso3 + plan_year`

## Data sources

1. **Health adaptation in city climate planning** (Nature Cities, 2026): main outcome dataset. If no public direct download is found, place the public source file manually in `data/raw/health_adaptation/`.
2. **C40 procedural justice** (Nature Cities, 2024): public derived variables from <https://github.com/CET-UiB/C40-Procedural-Justice>. Confidential policy paragraphs are not used or fabricated.
3. **Global Urban Demographic Dataset (GUDD)** (Nature Cities, 2026): public repository <https://github.com/zimmermaps/urban_demography> and linked public data where available.

## Reproducible pipeline

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the full pipeline:

```bash
python src/00_download_sources.py
python src/01_clean_health_adaptation.py
python src/02_clean_c40_justice.py
python src/03_clean_gudd.py
python src/04_build_city_crosswalk.py
python src/05_merge_city_plan_dataset.py
python src/06_validate_outputs.py
pytest
```

## Outputs

- `data/processed/merged_city_plan_health_demography_justice.csv`
- `data/processed/city_crosswalk.csv`
- `data/processed/merge_diagnostics.csv`
- `data/processed/variable_dictionary.csv`
- `reports/data_build_report.md`
- `notebooks/01_data_audit.ipynb`

## Data ethics and restrictions

The pipeline is conservative by design. It does not scrape paywalled content, bypass access controls, fabricate missing health variables, or redistribute restricted C40 policy paragraphs. Missing source files produce explicit placeholder outputs and are documented in the build report.
