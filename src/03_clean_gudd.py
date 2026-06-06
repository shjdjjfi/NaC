"""Clean GUDD city-year data and derive plan-year demographic context features."""
from __future__ import annotations

import pandas as pd

from utils import RAW_DIR, INTERIM_DIR, append_report_section, country_to_iso3, display_city, empty_frame, ensure_dirs, find_first_existing_column, normalize_city, read_table, setup_logging, write_csv

LOG = setup_logging(__name__)
CITY_YEAR_COLS = ["gudd_id","city_original","country_original","canonical_city","country","iso3","year","boundary_type","population_total","population_growth_rate","net_migration","migration_share_of_growth","natural_increase_rate","youth_share","elderly_share","dependency_ratio","sex_ratio","source_file","notes"]
FEATURE_COLS = ["canonical_city","country","iso3","plan_year","boundary_type","demographic_window_start","demographic_window_end","demographic_alignment_method","population_total_context","migration_share_context","dependency_ratio_context","youth_share_context","elderly_share_context","sex_ratio_context","population_growth_2000_2020","migration_share_mean_2000_2020","dependency_ratio_change_2000_2020","elderly_share_change_2000_2020","youth_share_change_2000_2020","sex_ratio_change_2000_2020"]


def clean_file(path):
    df = read_table(path)
    if df is None or df.empty:
        return None
    city_col = find_first_existing_column(df, ["city","City","urban_area","name","city_name"])
    year_col = find_first_existing_column(df, ["year","Year"])
    if city_col is None or year_col is None:
        return None
    country_col = find_first_existing_column(df, ["country","Country","nation"])
    iso_col = find_first_existing_column(df, ["iso3","ISO3","iso"])
    out = pd.DataFrame(index=df.index)
    out["city_original"] = df[city_col].map(display_city)
    out["country_original"] = df[country_col].map(display_city) if country_col else pd.NA
    out["canonical_city"] = out["city_original"].map(normalize_city)
    out["iso3"] = df[iso_col].astype(str).str.upper() if iso_col else out["country_original"].map(country_to_iso3)
    out["country"] = out["country_original"]
    out["year"] = pd.to_numeric(df[year_col], errors="coerce").astype("Int64")
    boundary_col = find_first_existing_column(df, ["boundary_type","boundary","type","static_dynamic"])
    out["boundary_type"] = df[boundary_col].astype(str).str.lower() if boundary_col else "unspecified"
    mapping = {
        "population_total":["population_total","total_population","population","pop","total_pop"],
        "population_growth_rate":["population_growth_rate","pop_growth","growth_rate"],
        "net_migration":["net_migration","netmig","migration_net"],
        "migration_share_of_growth":["migration_share_of_growth","migration_share","mig_share"],
        "natural_increase_rate":["natural_increase_rate","natural_change","natural_increase"],
        "youth_share":["youth_share","share_youth","age_0_14","age0_14"],
        "elderly_share":["elderly_share","share_elderly","age_65","age65"],
        "dependency_ratio":["dependency_ratio","dep_ratio"],
        "sex_ratio":["sex_ratio","male_female_ratio"],
    }
    for target, candidates in mapping.items():
        col = find_first_existing_column(df, candidates)
        out[target] = pd.to_numeric(df[col], errors="coerce") if col else pd.NA
    out["source_file"] = str(path.relative_to(RAW_DIR.parent.parent))
    out["notes"] = "public GUDD-like city-year source parsed; unavailable variables set to NA"
    out.insert(0, "gudd_id", [f"gudd_{path.stem}_{i+1:06d}" for i in range(len(out))])
    return out.dropna(subset=["canonical_city","year"], how="any")


def first_last_change(g, col):
    series = g[["year", col]].dropna().sort_values("year")
    if series.empty: return pd.NA
    y2000 = series.loc[series["year"] == 2000, col]
    y2020 = series.loc[series["year"] == 2020, col]
    first = y2000.iloc[0] if not y2000.empty else series.iloc[0][col]
    last = y2020.iloc[0] if not y2020.empty else series.iloc[-1][col]
    return last - first


def build_features(city_year):
    if city_year.empty:
        return empty_frame(FEATURE_COLS)
    rows = []
    preferred = city_year.copy()
    # Retain all boundary variants; if unspecified/multiple exist, downstream users can filter.
    for (city, iso3, boundary), g in preferred.groupby(["canonical_city","iso3","boundary_type"], dropna=False):
        country = g["country"].dropna().iloc[0] if not g["country"].dropna().empty else pd.NA
        long = {
            "population_growth_2000_2020": first_last_change(g, "population_total"),
            "migration_share_mean_2000_2020": g.loc[g["year"].between(2000, 2020), "migration_share_of_growth"].mean(),
            "dependency_ratio_change_2000_2020": first_last_change(g, "dependency_ratio"),
            "elderly_share_change_2000_2020": first_last_change(g, "elderly_share"),
            "youth_share_change_2000_2020": first_last_change(g, "youth_share"),
            "sex_ratio_change_2000_2020": first_last_change(g, "sex_ratio"),
        }
        for plan_year in range(2016, 2025):
            if plan_year <= 2020:
                start, end, method = max(2000, plan_year-2), min(2020, plan_year+2), "five_year_centered_mean_clipped_to_2000_2020"
            else:
                start, end, method = 2018, 2020, "pre_plan_2018_2020_mean"
            w = g[g["year"].between(start, end)]
            rows.append({
                "canonical_city": city, "country": country, "iso3": iso3, "plan_year": plan_year, "boundary_type": boundary,
                "demographic_window_start": start, "demographic_window_end": end, "demographic_alignment_method": method,
                "population_total_context": w["population_total"].mean(),
                "migration_share_context": w["migration_share_of_growth"].mean(),
                "dependency_ratio_context": w["dependency_ratio"].mean(),
                "youth_share_context": w["youth_share"].mean(),
                "elderly_share_context": w["elderly_share"].mean(),
                "sex_ratio_context": w["sex_ratio"].mean(), **long})
    return pd.DataFrame(rows, columns=FEATURE_COLS)


def main():
    ensure_dirs()
    root = RAW_DIR/"gudd"
    rds_files = list(root.rglob("*.rds")) + list(root.rglob("*.RDS"))
    files = [p for p in root.rglob("*") if p.suffix.lower() in {".csv",".parquet",".feather"}]
    frames = [clean_file(p) for p in files]
    frames = [f for f in frames if f is not None]
    city_year = pd.concat(frames, ignore_index=True) if frames else empty_frame(CITY_YEAR_COLS)
    for col in CITY_YEAR_COLS:
        if col not in city_year.columns: city_year[col] = pd.NA
    features = build_features(city_year)
    write_csv(city_year, INTERIM_DIR/"gudd_city_year_clean.csv")
    write_csv(features, INTERIM_DIR/"gudd_city_plan_features.csv")
    append_report_section("GUDD cleaning", f"Searched `{root}`. Read {len(frames)} usable Python-readable data table(s); found {len(rds_files)} RDS file(s). Output city-year rows: {len(city_year)}; plan-year feature rows: {len(features)}. RDS files require R conversion if they contain the public GUDD data not otherwise available.")
    LOG.info("Wrote %s city-year rows and %s feature rows", len(city_year), len(features))

if __name__ == "__main__":
    main()
