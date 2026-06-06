import pandas as pd


def test_no_duplicate_city_plan_keys():
    df = pd.read_csv('data/processed/merged_city_plan_health_demography_justice.csv')
    if not df.empty:
        assert not df.duplicated(['canonical_city','iso3','plan_year']).any()


def test_plan_year_range_and_future_demographic_method():
    df = pd.read_csv('data/processed/merged_city_plan_health_demography_justice.csv')
    if df.empty:
        return
    years = pd.to_numeric(df['plan_year'], errors='coerce')
    assert ((years.isna()) | (years.between(2016, 2024))).all()
    future = years > 2020
    if future.any():
        method = df.loc[future, 'demographic_alignment_method'].dropna().astype(str)
        assert method.str.contains('pre_plan_2018_2020_mean').all()
