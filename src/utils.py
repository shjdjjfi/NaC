"""Shared utilities for the city climate plan data build."""
from __future__ import annotations

import json
import logging
import re
import subprocess
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import pycountry
from unidecode import unidecode

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = REPO_ROOT / "reports"


def ensure_dirs() -> None:
    for path in [
        RAW_DIR / "health_adaptation",
        RAW_DIR / "c40_procedural_justice",
        RAW_DIR / "gudd",
        INTERIM_DIR,
        PROCESSED_DIR,
        REPORTS_DIR,
        REPO_ROOT / "notebooks",
        REPO_ROOT / "tests",
    ]:
        path.mkdir(parents=True, exist_ok=True)


def setup_logging(name: str) -> logging.Logger:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    return logging.getLogger(name)


def normalize_city(value: object) -> str | pd.NA:
    if pd.isna(value):
        return pd.NA
    text = unidecode(str(value)).strip().lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text or pd.NA


def display_city(value: object) -> object:
    if pd.isna(value):
        return pd.NA
    return str(value).strip()


def country_to_iso3(value: object) -> object:
    if pd.isna(value) or str(value).strip() == "":
        return pd.NA
    s = str(value).strip()
    if len(s) == 3 and s.isalpha():
        return s.upper()
    try:
        country = pycountry.countries.lookup(s)
        return country.alpha_3
    except LookupError:
        manual = {
            "usa": "USA", "united states": "USA", "united states of america": "USA",
            "uk": "GBR", "united kingdom": "GBR", "england": "GBR",
            "south korea": "KOR", "korea, republic of": "KOR", "republic of korea": "KOR",
            "russia": "RUS", "viet nam": "VNM", "vietnam": "VNM",
            "bolivia": "BOL", "venezuela": "VEN", "iran": "IRN", "tanzania": "TZA",
            "cote d ivoire": "CIV", "côte d’ivoire": "CIV", "cote d\'ivoire": "CIV", "ivory coast": "CIV",
        }
        return manual.get(normalize_city(s), pd.NA)


def iso3_to_country(iso3: object, fallback: object = pd.NA) -> object:
    if pd.isna(iso3):
        return fallback
    try:
        return pycountry.countries.get(alpha_3=str(iso3).upper()).name
    except Exception:
        return fallback


def find_first_existing_column(df: pd.DataFrame, candidates: Iterable[str]) -> str | None:
    lowered = {c.lower().strip(): c for c in df.columns}
    for cand in candidates:
        key = cand.lower().strip()
        if key in lowered:
            return lowered[key]
    # fuzzy-ish contains fallback for simple names
    for cand in candidates:
        token = cand.lower().strip().replace("_", " ")
        for col in df.columns:
            c = col.lower().replace("_", " ")
            if token == c or token in c:
                return col
    return None


def read_table(path: Path) -> pd.DataFrame | None:
    suffix = path.suffix.lower()
    try:
        if suffix == ".csv":
            return pd.read_csv(path)
        if suffix in {".xlsx", ".xls"}:
            return pd.read_excel(path)
        if suffix == ".dta":
            return pd.read_stata(path)
        if suffix == ".parquet":
            return pd.read_parquet(path)
        if suffix == ".feather":
            return pd.read_feather(path)
    except Exception as exc:
        logging.getLogger(__name__).warning("Could not read %s: %s", path, exc)
        return None
    return None


def empty_frame(columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(columns=columns)


def write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def run_git_clone_or_pull(url: str, dest: Path) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and (dest / ".git").exists():
        result = subprocess.run(["git", "-C", str(dest), "pull", "--ff-only"], text=True, capture_output=True)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)
        return "updated"
    if dest.exists() and any(dest.iterdir()):
        return f"Skipped clone because {dest} exists and is non-empty."
    result = subprocess.run(["git", "clone", "--depth", "1", url, str(dest)], text=True, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    return "cloned or updated"


def append_report_section(title: str, body: str) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = REPORTS_DIR / "data_build_report.md"
    existing = report.read_text() if report.exists() else "# Data build report\n\n"
    marker = f"## {title}\n"
    if marker in existing:
        existing = existing.split(marker)[0].rstrip() + "\n\n"
    report.write_text(existing + marker + body.strip() + "\n\n")


def safe_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def json_notebook(cells: list[dict]) -> dict:
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python", "pygments_lexer": "ipython3"}}, "nbformat": 4, "nbformat_minor": 5}


def code_cell(source: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": source.splitlines(True)}


def markdown_cell(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(True)}


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))
