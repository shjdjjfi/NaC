from pathlib import Path
import pandas as pd

FINAL = Path('data/processed/merged_city_plan_health_demography_justice.csv')
REQUIRED = {'canonical_city','country','iso3','plan_year','health_prioritization_level_numeric','procedural_justice_any','population_total_context','matched_to_c40','matched_to_gudd','missing_critical_outcome','missing_critical_demographics','missing_critical_justice'}

def test_final_file_exists_and_schema():
    assert FINAL.exists()
    df = pd.read_csv(FINAL)
    assert REQUIRED.issubset(df.columns)

def test_processed_support_files_exist():
    for path in ['data/processed/city_crosswalk.csv','data/processed/merge_diagnostics.csv','data/processed/variable_dictionary.csv','reports/data_build_report.md']:
        assert Path(path).exists()
