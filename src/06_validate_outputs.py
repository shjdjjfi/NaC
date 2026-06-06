"""Validate merged outputs and write diagnostics, variable dictionary, report, and audit notebook."""
from __future__ import annotations

import pandas as pd

from utils import PROCESSED_DIR, REPORTS_DIR, REPO_ROOT, append_report_section, code_cell, empty_frame, ensure_dirs, json_notebook, markdown_cell, setup_logging, write_csv, write_json

LOG = setup_logging(__name__)

BINARY = ["has_physical_health","has_mental_health","has_social_health","has_equity_or_justice","procedural_justice_any","matched_to_c40","matched_to_gudd","manual_review_required","missing_critical_outcome","missing_critical_demographics","missing_critical_justice"]


def load_final():
    path = PROCESSED_DIR/"merged_city_plan_health_demography_justice.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def validate(df):
    errors = []
    if df.empty:
        return errors
    dup = df.duplicated(["canonical_city","iso3","plan_year"], keep=False)
    if dup.any(): errors.append(f"Duplicate city-plan keys: {int(dup.sum())}")
    years = pd.to_numeric(df["plan_year"], errors="coerce")
    bad_year = years.notna() & ~years.between(2016, 2024)
    if bad_year.any(): errors.append(f"plan_year outside 2016-2024: {int(bad_year.sum())}")
    hp = pd.to_numeric(df["health_prioritization_level_numeric"], errors="coerce")
    bad_hp = hp.notna() & ~hp.isin([0,1,2,3,4])
    if bad_hp.any(): errors.append(f"health_prioritization_level_numeric outside 0-4: {int(bad_hp.sum())}")
    for col in BINARY:
        if col in df:
            vals = pd.to_numeric(df[col], errors="coerce")
            bad = vals.notna() & ~vals.isin([0,1])
            if bad.any(): errors.append(f"{col} contains non-binary values: {int(bad.sum())}")
    future = years > 2020
    if future.any() and "demographic_alignment_method" in df:
        bad = future & df["demographic_alignment_method"].notna() & ~df["demographic_alignment_method"].astype(str).str.contains("pre_plan_2018_2020_mean")
        if bad.any(): errors.append(f"Future plan demographic rows not marked pre-plan: {int(bad.sum())}")
    return errors


def diagnostics(df):
    if df.empty:
        return pd.DataFrame([{"metric":"health_rows_total","count":0,"percentage":pd.NA,"details":"health source unavailable or empty"}])
    total = len(df)
    rows = [{"metric":"health_rows_total","count":total,"percentage":100.0,"details":"base health city-plan rows"}]
    for col, label in [("matched_to_c40","matched_to_c40"),("matched_to_gudd","matched_to_gudd"),("manual_review_required","manual_review_required")]:
        count = int(df[col].fillna(False).astype(bool).sum()) if col in df else 0
        rows.append({"metric":label,"count":count,"percentage":round(100*count/total,2) if total else pd.NA,"details":""})
    unmatched = df.loc[~df.get("matched_to_c40", False).fillna(False).astype(bool) | ~df.get("matched_to_gudd", False).fillna(False).astype(bool), ["canonical_city","iso3","plan_year"]].drop_duplicates()
    rows.append({"metric":"unmatched_city_plans","count":len(unmatched),"percentage":round(100*len(unmatched)/total,2),"details":"; ".join(unmatched.astype(str).agg("/".join, axis=1).head(50).tolist())})
    return pd.DataFrame(rows)


def variable_dictionary(df):
    labels = {
        "canonical_city":"Normalized city name used for matching", "iso3":"ISO 3166-1 alpha-3 country code", "plan_year":"Climate plan year",
        "health_prioritization_level_numeric":"Conservative 0-4 numeric health prioritization score", "procedural_justice_any":"Any public procedural justice indicator positive", "population_total_context":"Mean population in plan-aligned demographic window",
    }
    rows = []
    for col in df.columns if not df.empty else []:
        if col.startswith("c40_") or col in ["procedural_justice_any","procedural_justice_engagement","equity_pledge_status","c40_membership_year","city_level_population","city_level_gdp"]:
            src = "C40 procedural justice"
        elif col.startswith("health_") or col in ["has_physical_health","has_mental_health","has_social_health","has_equity_or_justice","implementation_readiness_score","plan_type","region","income_group"]:
            src = "Health adaptation"
        elif any(t in col for t in ["population","migration","dependency","youth","elderly","sex_ratio","demographic","boundary"]):
            src = "GUDD"
        else:
            src = "derived/merge diagnostic"
        rows.append({"variable_name":col,"variable_label":labels.get(col,col.replace("_"," ").title()),"source_dataset":src,"source_file":"see source_file columns and report","derivation_rule":"standardized/merged; see scripts for exact rule","unit":"city-plan","allowed_values":"documented where categorical/binary","missing_value_meaning":"source unavailable, not matched, or variable not present in public data","notes":"No restricted C40 paragraphs or fabricated values."})
    if not rows:
        rows.append({"variable_name":"placeholder","variable_label":"Placeholder because final dataset has zero rows","source_dataset":"none","source_file":"none","derivation_rule":"created to document unavailable inputs","unit":"none","allowed_values":"none","missing_value_meaning":"source data unavailable","notes":"Run pipeline after adding public health source."})
    return pd.DataFrame(rows)


def write_report(df, diag, errors):
    schema = ", ".join(df.columns.tolist()) if not df.empty else "Final CSV exists with required columns but contains zero rows because the health base source is unavailable."
    merge_rates = diag.to_csv(index=False)
    limitations = """
- The expected health adaptation sample is small (around 55 city plans), so inference will be fragile.
- C40 selected policy paragraphs may be confidential/available only upon request; this pipeline uses only public derived variables.
- GUDD covers 2000–2020. Plan years after 2020 use pre-plan 2018–2020 demographic context, not observed 2021–2024 values.
- City boundaries can differ across climate plans, C40 city definitions, and GUDD static/dynamic urban boundaries.
- City-name matching is conservative and flags fuzzy matches requiring manual review.
- Raw data licensing/redistribution may be unclear; raw cloned repositories are ignored by git and should be reviewed before sharing.
"""
    body = f"""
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
{merge_rates}

### 8. Unmatched cities
See `merge_diagnostics.csv` metric `unmatched_city_plans`.

### 9. Manual review list
See `city_crosswalk.csv` rows where `manual_review_required` is true.

### 10. Final schema
{schema}

### 11. Known limitations
{limitations}

### 12. Recommended next steps before analysis
Obtain/verify the health adaptation coding file, review data licenses, inspect fuzzy matches manually, and compare static versus dynamic boundary GUDD variants.

Validation errors: {errors or 'none'}
"""
    append_report_section("Validation and final report", body)


def write_notebook():
    nb = json_notebook([
        markdown_cell("# Data audit preview\nExploratory only; run after building the processed dataset."),
        code_cell("import pandas as pd\npath='data/processed/merged_city_plan_health_demography_justice.csv'\ndf=pd.read_csv(path)\nprint('shape', df.shape)\ndisplay(df.head(10))"),
        code_cell("missing = df.isna().mean().sort_values(ascending=False).rename('missing_share')\ndisplay(missing.to_frame())"),
        code_cell("display(df['health_prioritization_level_numeric'].value_counts(dropna=False).sort_index() if 'health_prioritization_level_numeric' in df else 'missing column')"),
        code_cell("display(df.groupby(['region','income_group'], dropna=False).size().rename('plans').reset_index() if {'region','income_group'} <= set(df.columns) else 'missing columns')"),
        code_cell("for c in ['matched_to_c40','matched_to_gudd']:\n    print(c, df[c].mean() if c in df and len(df) else None)"),
        code_cell("cols=['health_prioritization_level_numeric','population_total_context','migration_share_context','dependency_ratio_context','youth_share_context','elderly_share_context','sex_ratio_context']\nprint('Exploratory only correlation table')\ndisplay(df[[c for c in cols if c in df]].corr(numeric_only=True))"),
    ])
    write_json(REPO_ROOT/"notebooks"/"01_data_audit.ipynb", nb)


def main():
    ensure_dirs()
    df = load_final()
    errors = validate(df)
    diag = diagnostics(df)
    write_csv(diag, PROCESSED_DIR/"merge_diagnostics.csv")
    write_csv(variable_dictionary(df), PROCESSED_DIR/"variable_dictionary.csv")
    write_report(df, diag, errors)
    write_notebook()
    if errors:
        raise SystemExit("Validation failed: " + "; ".join(errors))
    LOG.info("Validation passed")

if __name__ == "__main__":
    main()
