"""Clean public health adaptation city-plan coding files if available."""
from __future__ import annotations

import pandas as pd

from utils import RAW_DIR, INTERIM_DIR, append_report_section, country_to_iso3, display_city, empty_frame, ensure_dirs, find_first_existing_column, normalize_city, read_table, setup_logging, write_csv

LOG = setup_logging(__name__)
REQ = ["health_id","city_original","country_original","canonical_city","country","iso3","plan_year","plan_type","region","income_group","health_prioritization_level_raw","health_prioritization_level_numeric","has_physical_health","has_mental_health","has_social_health","has_equity_or_justice","implementation_readiness_score","source_file","notes"]

LEVEL_MAP = {"not meaningfully included":0,"not included":0,"none":0,"acknowledged":1,"acknowledge":1,"considered":2,"consider":2,"committed":3,"commitment":3,"prioritized":4,"prioritised":4,"holistic":4,"integrated":4}


def map_level(v):
    if pd.isna(v): return pd.NA
    if isinstance(v, (int,float)) and not pd.isna(v):
        return int(v) if v in [0,1,2,3,4] else pd.NA
    text = str(v).strip().lower()
    for k, val in LEVEL_MAP.items():
        if k in text:
            return val
    return pd.NA


def map_binary(s):
    if s is None: return pd.Series(dtype="Int64")
    return s.map(lambda v: pd.NA if pd.isna(v) else (1 if str(v).strip().lower() in {"1","yes","y","true","t","included","present"} else (0 if str(v).strip().lower() in {"0","no","n","false","f","absent","not included"} else pd.NA))).astype("Int64")


def clean_file(path):
    df = read_table(path)
    if df is None or df.empty:
        return None
    out = pd.DataFrame(index=df.index)
    city_col = find_first_existing_column(df, ["city","City","municipality","city_name"])
    country_col = find_first_existing_column(df, ["country","Country","nation"])
    year_col = find_first_existing_column(df, ["plan_year","year","Plan Year","publication_year"])
    level_col = find_first_existing_column(df, ["health_prioritization_level","health prioritization level","health_priority","health_level"])
    out["city_original"] = df[city_col].map(display_city) if city_col else pd.NA
    out["country_original"] = df[country_col].map(display_city) if country_col else pd.NA
    out["canonical_city"] = out["city_original"].map(normalize_city)
    out["iso3"] = df[find_first_existing_column(df, ["iso3","ISO3"])] if find_first_existing_column(df, ["iso3","ISO3"]) else out["country_original"].map(country_to_iso3)
    out["country"] = out.apply(lambda r: r["country_original"] if pd.notna(r["country_original"]) else r["iso3"], axis=1)
    out["plan_year"] = pd.to_numeric(df[year_col], errors="coerce").astype("Int64") if year_col else pd.NA
    for target, candidates in {"plan_type":["plan_type","Plan Type"],"region":["region","Region"],"income_group":["income_group","Income Group"]}.items():
        col = find_first_existing_column(df, candidates)
        out[target] = df[col] if col else pd.NA
    out["health_prioritization_level_raw"] = df[level_col] if level_col else pd.NA
    out["health_prioritization_level_numeric"] = out["health_prioritization_level_raw"].map(map_level).astype("Int64")
    for target, candidates in {
        "has_physical_health":["physical_health","has_physical_health"],
        "has_mental_health":["mental_health","has_mental_health"],
        "has_social_health":["social_health","has_social_health"],
        "has_equity_or_justice":["equity","justice","has_equity_or_justice"],
    }.items():
        col = find_first_existing_column(df, candidates)
        out[target] = map_binary(df[col]) if col else pd.Series([pd.NA]*len(df), dtype="Int64")
    score_col = find_first_existing_column(df, ["implementation_readiness_score","implementation readiness","readiness"])
    out["implementation_readiness_score"] = pd.to_numeric(df[score_col], errors="coerce") if score_col else pd.NA
    out["source_file"] = str(path.relative_to(RAW_DIR.parent.parent))
    out["notes"] = "public health source parsed; unavailable variables set to NA"
    out.insert(0, "health_id", [f"health_{i+1:04d}" for i in range(len(out))])
    preserve = [c for c in df.columns if c not in set([city_col,country_col,year_col,level_col]) and c not in out.columns]
    for c in preserve:
        out[f"health_source_{c}"] = df[c]
    return out


def main():
    ensure_dirs()
    files = [p for p in (RAW_DIR/"health_adaptation").rglob("*") if p.suffix.lower() in {".csv",".xlsx",".xls",".dta",".parquet",".feather"}]
    frames = [clean_file(p) for p in files]
    frames = [f for f in frames if f is not None]
    if frames:
        out = pd.concat(frames, ignore_index=True)
    else:
        out = empty_frame(REQ)
    for col in REQ:
        if col not in out.columns: out[col] = pd.NA
    write_csv(out, INTERIM_DIR/"health_adaptation_clean.csv")
    append_report_section("Health adaptation cleaning", f"Read {len(frames)} public health adaptation file(s). Output rows: {len(out)}. If zero rows, place a legitimate public source file in `data/raw/health_adaptation/`. Missing variables are NA, not fabricated.")
    LOG.info("Wrote %s rows", len(out))

if __name__ == "__main__":
    main()
