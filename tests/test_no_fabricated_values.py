from pathlib import Path
import pandas as pd

BINARY = ['has_physical_health','has_mental_health','has_social_health','has_equity_or_justice','procedural_justice_any']

def test_health_scores_and_binary_values_are_conservative():
    df = pd.read_csv('data/processed/merged_city_plan_health_demography_justice.csv')
    if df.empty:
        return
    hp = pd.to_numeric(df['health_prioritization_level_numeric'], errors='coerce')
    assert ((hp.isna()) | (hp.isin([0,1,2,3,4]))).all()
    for col in BINARY:
        vals = pd.to_numeric(df[col], errors='coerce')
        assert ((vals.isna()) | (vals.isin([0,1]))).all()


def test_report_documents_restricted_c40_and_missing_health():
    text = Path('reports/data_build_report.md').read_text().lower()
    assert 'confidential' in text or 'restricted' in text
    assert 'health adaptation' in text
