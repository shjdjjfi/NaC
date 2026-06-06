"""Clean public derived C40 procedural justice variables."""
from __future__ import annotations

import pandas as pd

from utils import RAW_DIR, INTERIM_DIR, append_report_section, country_to_iso3, display_city, empty_frame, ensure_dirs, find_first_existing_column, normalize_city, read_table, setup_logging, write_csv

LOG = setup_logging(__name__)
REQ = ["c40_id","city_original","country_original","canonical_city","country","iso3","plan_year","procedural_justice_engagement","equity_pledge_status","c40_membership_year","city_level_population","city_level_gdp","policy_choice_topic_variables","policy_action_topic_variables","procedural_justice_any","c40_plan_year_status","source_file","notes"]


def binary_any(row):
    """Conservative composite for public procedural indicators.

    Numeric positive values count as evidence. String categories are only
    counted when they are clearly affirmative; explicit negative labels such
    as "Non-inclusive" are coded 0.
    """
    seen = False
    any_positive = False
    positive = {"1", "yes", "y", "true", "inclusive", "included", "present", "engaged", "participatory"}
    negative = {"0", "no", "n", "false", "non-inclusive", "non inclusive", "not inclusive", "absent"}
    for v in row:
        if pd.isna(v):
            continue
        seen = True
        num = pd.to_numeric(pd.Series([v]), errors="coerce").iloc[0]
        if pd.notna(num):
            any_positive = any_positive or num > 0
            continue
        text = str(v).strip().lower()
        if text in negative:
            continue
        if text in positive:
            any_positive = True
    if not seen:
        return pd.NA
    return int(any_positive)


def clean_table(path):
    df = read_table(path)
    if df is None or df.empty:
        return None
    city_col = find_first_existing_column(df, ["city","City","city_name","municipality"])
    if city_col is None:
        LOG.info("Skipping %s: no city column", path)
        return None
    country_col = find_first_existing_column(df, ["country","Country","nation"])
    year_col = find_first_existing_column(df, ["plan_year","year","policy_year"])
    iso_col = find_first_existing_column(df, ["iso3","ISO3"])
    out = pd.DataFrame(index=df.index)
    out["city_original"] = df[city_col].map(display_city)
    out["country_original"] = df[country_col].map(display_city) if country_col else pd.NA
    out["canonical_city"] = out["city_original"].map(normalize_city)
    out["iso3"] = df[iso_col].astype(str).str.upper() if iso_col else out["country_original"].map(country_to_iso3)
    out["country"] = out["country_original"]
    out["plan_year"] = pd.to_numeric(df[year_col], errors="coerce").astype("Int64") if year_col else pd.NA
    out["c40_plan_year_status"] = "available" if year_col else "missing"
    mappings = {
        "procedural_justice_engagement":["procedural_justice_engagement","engagement","participation","procedural justice"],
        "equity_pledge_status":["equity_pledge_status","equity pledge","pledge"],
        "c40_membership_year":["membership_year","c40_membership_year"],
        "city_level_population":["population","pop","city_level_population"],
        "city_level_gdp":["gdp","city_level_gdp"],
    }
    for target, candidates in mappings.items():
        col = find_first_existing_column(df, candidates)
        out[target] = df[col] if col else pd.NA
    choice_cols = [c for c in df.columns if "choice" in c.lower() and "topic" in c.lower()]
    action_cols = [c for c in df.columns if "action" in c.lower() and "topic" in c.lower()]
    out["policy_choice_topic_variables"] = ";".join(choice_cols) if choice_cols else pd.NA
    out["policy_action_topic_variables"] = ";".join(action_cols) if action_cols else pd.NA
    proc_cols = [c for c in df.columns if any(t in c.lower() for t in ["procedural", "particip", "engagement", "consult", "stakeholder"])]
    out["procedural_justice_any"] = df[proc_cols].apply(binary_any, axis=1).astype("Int64") if proc_cols else pd.Series([pd.NA]*len(df), dtype="Int64")
    out["source_file"] = str(path.relative_to(RAW_DIR.parent.parent))
    out["notes"] = "public derived C40 variables only; confidential paragraphs not used"
    for c in df.columns:
        safe = c if str(c).startswith("c40_") else f"c40_{c}"
        if safe not in out.columns:
            out[safe] = df[c]
    out.insert(0, "c40_id", [f"c40_{path.stem}_{i+1:04d}" for i in range(len(out))])
    return out


def main():
    ensure_dirs()
    root = RAW_DIR/"c40_procedural_justice"
    files = [p for p in root.rglob("*") if p.suffix.lower() in {".csv",".xlsx",".xls",".dta"} and not p.name.startswith("~")]
    frames = [clean_table(p) for p in files]
    frames = [f for f in frames if f is not None]
    if frames:
        out = pd.concat(frames, ignore_index=True)
        out = out.drop_duplicates(subset=["canonical_city","iso3","plan_year","source_file"], keep="first")
    else:
        out = empty_frame(REQ)
    for col in REQ:
        if col not in out.columns: out[col] = pd.NA
    write_csv(out, INTERIM_DIR/"c40_justice_clean.csv")
    append_report_section("C40 procedural justice cleaning", f"Searched `{root}` and read {len(frames)} usable public table(s). Output rows: {len(out)}. Only public derived variables/regression files are used; restricted paragraphs are not required or redistributed.")
    LOG.info("Wrote %s rows", len(out))

if __name__ == "__main__":
    main()
