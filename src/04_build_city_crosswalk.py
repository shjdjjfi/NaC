"""Build conservative crosswalk between health, C40, and GUDD city names."""
from __future__ import annotations

import pandas as pd
from rapidfuzz import fuzz, process

from utils import INTERIM_DIR, PROCESSED_DIR, append_report_section, empty_frame, ensure_dirs, setup_logging, write_csv

LOG = setup_logging(__name__)
COLS = ["canonical_city","country","iso3","city_name_health","city_name_c40","city_name_gudd","match_health_c40","match_health_gudd","match_type_health_c40","match_type_health_gudd","fuzzy_score_health_c40","fuzzy_score_health_gudd","boundary_warning","manual_review_required","notes"]
OVERRIDE_COLS = ["source_dataset","city_original","country_original","canonical_city_override","iso3_override","reason"]


def load(path, cols):
    return pd.read_csv(path) if path.exists() else empty_frame(cols)


def unique_cities(df, source):
    if df.empty: return empty_frame(["canonical_city","country","iso3",f"city_name_{source}"])
    name_col = "city_original" if "city_original" in df.columns else "canonical_city"
    out = df[["canonical_city","country","iso3",name_col]].drop_duplicates().rename(columns={name_col:f"city_name_{source}"})
    return out.dropna(subset=["canonical_city"], how="any")


def best_match(row, candidates, name_col):
    iso = row.get("iso3")
    city = row.get("canonical_city")
    same = candidates[candidates["iso3"].astype(str) == str(iso)] if "iso3" in candidates else candidates.iloc[0:0]
    if same.empty or pd.isna(city):
        return pd.NA, False, "unmatched", pd.NA
    exact = same[same["canonical_city"] == city]
    if not exact.empty:
        return exact.iloc[0][name_col], True, "exact_iso3_city", 100
    choices = same["canonical_city"].dropna().unique().tolist()
    if not choices:
        return pd.NA, False, "unmatched", pd.NA
    match = process.extractOne(str(city), choices, scorer=fuzz.token_sort_ratio)
    if not match:
        return pd.NA, False, "unmatched", pd.NA
    matched_city, score, _ = match
    matched_name = same.loc[same["canonical_city"] == matched_city, name_col].iloc[0]
    if score >= 95:
        return matched_name, True, "auto_fuzzy_high", score
    if score >= 85:
        return matched_name, False, "manual_review_required", score
    return pd.NA, False, "unmatched", score


def main():
    ensure_dirs()
    override_path = INTERIM_DIR/"manual_city_crosswalk_overrides.csv"
    if not override_path.exists():
        write_csv(empty_frame(OVERRIDE_COLS), override_path)
    health = unique_cities(load(INTERIM_DIR/"health_adaptation_clean.csv", []), "health")
    c40 = unique_cities(load(INTERIM_DIR/"c40_justice_clean.csv", []), "c40")
    gudd = unique_cities(load(INTERIM_DIR/"gudd_city_year_clean.csv", []), "gudd")
    rows = []
    for _, h in health.iterrows():
        c40_name, c40_ok, c40_type, c40_score = best_match(h, c40, "city_name_c40")
        gudd_name, gudd_ok, gudd_type, gudd_score = best_match(h, gudd, "city_name_gudd")
        manual = c40_type == "manual_review_required" or gudd_type == "manual_review_required"
        rows.append({
            "canonical_city": h["canonical_city"], "country": h.get("country"), "iso3": h.get("iso3"), "city_name_health": h.get("city_name_health"),
            "city_name_c40": c40_name, "city_name_gudd": gudd_name,
            "match_health_c40": c40_ok, "match_health_gudd": gudd_ok,
            "match_type_health_c40": c40_type, "match_type_health_gudd": gudd_type,
            "fuzzy_score_health_c40": c40_score, "fuzzy_score_health_gudd": gudd_score,
            "boundary_warning": pd.NA, "manual_review_required": manual,
            "notes": "matches constrained within iso3; overrides file applied last if populated"})
    out = pd.DataFrame(rows, columns=COLS) if rows else empty_frame(COLS)
    overrides = pd.read_csv(override_path)
    if not overrides.empty and not out.empty:
        for _, o in overrides.iterrows():
            mask = (out["city_name_health"].astype(str) == str(o.get("city_original"))) | (out["canonical_city"].astype(str) == str(o.get("city_original")))
            if pd.notna(o.get("iso3_override")): mask &= out["iso3"].astype(str).eq(str(o.get("iso3_override")))
            out.loc[mask, "canonical_city"] = o.get("canonical_city_override", out.loc[mask, "canonical_city"])
            out.loc[mask, "notes"] = out.loc[mask, "notes"].astype(str) + "; manual override: " + str(o.get("reason"))
            out.loc[mask, "manual_review_required"] = False
    write_csv(out, PROCESSED_DIR/"city_crosswalk.csv")
    append_report_section("City matching procedure", f"Built crosswalk from {len(health)} health cities, {len(c40)} C40 cities, and {len(gudd)} GUDD cities. Matching never crosses ISO3 countries. Manual-review rows: {int(out['manual_review_required'].fillna(False).sum()) if not out.empty else 0}.")
    LOG.info("Wrote crosswalk rows: %s", len(out))

if __name__ == "__main__":
    main()
