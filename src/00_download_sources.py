"""Download public source repositories and create manual-source instructions."""
from __future__ import annotations

from pathlib import Path

from utils import RAW_DIR, append_report_section, ensure_dirs, run_git_clone_or_pull, setup_logging

LOG = setup_logging(__name__)

SOURCES = {
    "c40": ("https://github.com/CET-UiB/C40-Procedural-Justice.git", RAW_DIR / "c40_procedural_justice" / "C40-Procedural-Justice"),
    "gudd": ("https://github.com/zimmermaps/urban_demography.git", RAW_DIR / "gudd" / "urban_demography"),
}


def write_health_manual_readme() -> None:
    path = RAW_DIR / "health_adaptation" / "README_SOURCE_NEEDED.md"
    path.write_text(
        "# Manual source needed: health adaptation dataset\n\n"
        "This pipeline did not find a programmatic public download for the Nature Cities (2026) "
        "health adaptation city-plan coding dataset. Do not scrape paywalled content or bypass "
        "access controls.\n\n"
        "Place any legitimately obtained public CSV/XLSX/DTA/Parquet file in this directory. "
        "The cleaner will look for columns such as city, country, plan_year, plan_type, region, "
        "income_group, health_prioritization_level, physical_health, mental_health, social_health, "
        "equity/justice, and implementation_readiness. Missing variables are retained as NA and "
        "documented rather than fabricated.\n"
    )


def main() -> None:
    ensure_dirs()
    successes: list[str] = []
    failures: list[str] = []
    for name, (url, dest) in SOURCES.items():
        try:
            msg = run_git_clone_or_pull(url, dest)
            LOG.info("Prepared %s at %s", name, dest)
            successes.append(f"- {name}: {url} -> `{dest.relative_to(RAW_DIR.parent.parent)}` ({msg or 'ok'})")
        except Exception as exc:
            LOG.warning("Could not prepare %s from %s: %s", name, url, exc)
            failures.append(f"- {name}: {url} failed with `{exc}`")
            (dest.parent / f"README_{name.upper()}_SOURCE_NEEDED.md").write_text(
                f"# Manual source needed: {name}\n\nClone or download {url} into `{dest}`. Error: {exc}\n"
            )
    write_health_manual_readme()
    append_report_section(
        "Data sources used",
        "Public source preparation attempted.\n\n"
        + "\n".join(successes or ["- No repositories downloaded successfully."])
        + "\n\nHealth adaptation source requires manual placement unless a public direct download is added.\n\n"
        + ("Failures:\n" + "\n".join(failures) if failures else "No repository clone failures recorded."),
    )


if __name__ == "__main__":
    main()
