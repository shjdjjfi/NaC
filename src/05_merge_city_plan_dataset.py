"""Merge health base table with C40 justice variables and GUDD demographic features."""
from __future__ import annotations

import pandas as pd

from utils import INTERIM_DIR, PROCESSED_DIR, append_report_section, empty_frame, ensure_dirs, setup_logging, write_csv

LOG = setup_logging(__name__)
FINAL_COLS = ["canonical_city","country","iso3","plan_year","health_prioritization_level_numeric","health_prioritization_level_raw","has_physical_health","has_mental_health","has_social_health","has_equity_or_justice","implementation_readiness_score","procedural_justice_any","procedural_justice_engagement","equity_pledge_status","c40_membership_year","c40_plan_year_status","population_total_context","migration_share_context","dependency_ratio_context","youth_share_context","elderly_share_context","sex_ratio_context","population_growth_2000_2020","migration_share_mean_2000_2020","dependency_ratio_change_2000_2020","elderly_share_change_2000_2020","youth_share_change_2000_2020","sex_ratio_change_2000_2020","demographic_window_start","demographic_window_end","demographic_alignment_method","boundary_type","region","income_group","plan_type","city_level_population","city_level_gdp","matched_to_c40","matched_to_gudd","match_type_health_c40","match_type_health_gudd","manual_review_required","missing_critical_outcome","missing_critical_demographics","missing_critical_justice"]


def load(path):
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def select_c40_for_health(health, c40):
    if health.empty or c40.empty:
        return pd.DataFrame(index=health.index)
    rows = []
    for idx, h in health.iterrows():
        cand = c40[(c40["canonical_city"].astype(str)==str(h["canonical_city"])) & (c40["iso3"].astype(str)==str(h["iso3"]))].copy()
        if cand.empty:
            rows.append({"_health_index": idx})
            continue
        if "plan_year" in cand.columns and pd.notna(h.get("plan_year")):
            cand["_year_dist"] = (pd.to_numeric(cand["plan_year"], errors="coerce") - int(h["plan_year"])).abs()
            cand = cand.sort_values(["_year_dist"], na_position="last")
        chosen = cand.iloc[0].to_dict()
        chosen["_health_index"] = idx
        rows.append(chosen)
    return pd.DataFrame(rows).set_index("_health_index")


def main():
    ensure_dirs()
    health = load(INTERIM_DIR/"health_adaptation_clean.csv")
    c40 = load(INTERIM_DIR/"c40_justice_clean.csv")
    gudd = load(INTERIM_DIR/"gudd_city_plan_features.csv")
    cross = load(PROCESSED_DIR/"city_crosswalk.csv")
    if health.empty:
        out = empty_frame(FINAL_COLS)
    else:
        out = health.copy()
        c40_sel = select_c40_for_health(out, c40)
        c40_keep = [c for c in ["procedural_justice_any","procedural_justice_engagement","equity_pledge_status","c40_membership_year","c40_plan_year_status","city_level_population","city_level_gdp"] if c in c40_sel.columns]
        for c in c40_keep:
            out[c] = c40_sel[c].values
        if not gudd.empty:
            # Prefer static boundaries when available; otherwise first deterministic variant.
            g = gudd.copy()
            g["_boundary_rank"] = g["boundary_type"].astype(str).str.contains("static", case=False, na=False).map(lambda x: 0 if x else 1)
            g = g.sort_values(["canonical_city","iso3","plan_year","_boundary_rank","boundary_type"]).drop_duplicates(["canonical_city","iso3","plan_year"], keep="first")
            out = out.merge(g.drop(columns=["country"], errors="ignore"), on=["canonical_city","iso3","plan_year"], how="left")
        if not cross.empty:
            out = out.merge(cross[["canonical_city","iso3","match_type_health_c40","match_type_health_gudd","manual_review_required"]], on=["canonical_city","iso3"], how="left")
        out["matched_to_c40"] = out.get("procedural_justice_any", pd.Series([pd.NA]*len(out))).notna()
        out["matched_to_gudd"] = out.get("population_total_context", pd.Series([pd.NA]*len(out))).notna()
        out["missing_critical_outcome"] = out["health_prioritization_level_numeric"].isna() if "health_prioritization_level_numeric" in out else True
        out["missing_critical_demographics"] = ~out["matched_to_gudd"]
        out["missing_critical_justice"] = ~out["matched_to_c40"]
        for col in FINAL_COLS:
            if col not in out.columns: out[col] = pd.NA
        out = out[FINAL_COLS + [c for c in out.columns if c not in FINAL_COLS]]
    write_csv(out, PROCESSED_DIR/"merged_city_plan_health_demography_justice.csv")
    append_report_section("Final merge", f"Merged dataset rows: {len(out)}. C40 matches: {int(out['matched_to_c40'].sum()) if not out.empty else 0}; GUDD matches: {int(out['matched_to_gudd'].sum()) if not out.empty else 0}.")
    LOG.info("Wrote merged rows: %s", len(out))

if __name__ == "__main__":
    main()
