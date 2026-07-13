import pandas as pd
import pytest

from data_cleaner import (
    CleaningReport,
    normalize_company,
    parse_flexible_date,
    normalize_dates,
    normalize_phone,
    normalize_boolean_ish,
    fill_noncritical_gap,
    remove_duplicates,
    flag_missing_critical,
)


@pytest.fixture
def report():
    return CleaningReport()


def test_normalize_company_trims_and_title_cases(report):
    result = normalize_company(pd.Series(["  acme corp", "ACME CORP "]), report)
    assert result.iloc[0] == "Acme Corp"
    assert result.iloc[1] == "Acme Corp"


def test_normalize_company_preserves_llc_uppercase(report):
    result = normalize_company(pd.Series(["delta freight llc"]), report)
    assert result.iloc[0] == "Delta Freight LLC"


def test_normalize_company_does_not_overcorrect_corp(report):
    # Corp/Inc are conventionally mixed-case, not all-caps -- title() already
    # handles them correctly and they should NOT be forced uppercase.
    result = normalize_company(pd.Series(["acme corp"]), report)
    assert result.iloc[0] == "Acme Corp"
    assert result.iloc[0] != "Acme CORP"


@pytest.mark.parametrize("raw,expected", [
    ("01/15/2024", "2024-01-15"),
    ("2024-02-03", "2024-02-03"),
    ("04-11-2024", "2024-04-11"),
    ("2024.05.19", "2024-05-19"),
    ("2024/09/14", "2024-09-14"),
])
def test_parse_flexible_date_handles_common_formats(raw, expected):
    result = parse_flexible_date(raw)
    assert result.strftime("%Y-%m-%d") == expected


def test_parse_flexible_date_unparseable_returns_nat():
    assert pd.isna(parse_flexible_date("03/2024"))


def test_normalize_dates_reports_unparseable_count(report):
    normalize_dates(pd.Series(["01/15/2024", "03/2024"]), report)
    assert "1 value(s) were unparseable" in report.entries[-1]


@pytest.mark.parametrize("raw,expected", [
    ("555-201-3344", "(555) 201-3344"),
    ("(555) 201-3344", "(555) 201-3344"),
    ("555.201.3344", "(555) 201-3344"),
    ("5552013344", "(555) 201-3344"),
])
def test_normalize_phone_standardizes_valid_numbers(raw, expected):
    assert normalize_phone(raw) == expected


def test_normalize_phone_rejects_invalid_length():
    assert pd.isna(normalize_phone("12345"))


@pytest.mark.parametrize("raw,expected", [
    ("Yes", "Yes"), ("yes", "Yes"), ("Y", "Yes"), ("1", "Yes"), ("TRUE", "Yes"),
    ("No", "No"), ("no", "No"), ("N", "No"), ("0", "No"), ("false", "No"),
])
def test_normalize_boolean_ish_standardizes_variants(report, raw, expected):
    result = normalize_boolean_ish(pd.Series([raw]), report, "active")
    assert result.iloc[0] == expected


def test_normalize_boolean_ish_unrecognized_value_becomes_na(report):
    result = normalize_boolean_ish(pd.Series(["maybe"]), report, "active")
    assert pd.isna(result.iloc[0])


def test_fill_noncritical_gap_uses_placeholder(report):
    result = fill_noncritical_gap(pd.Series(["West", None]), report, "region")
    assert result.iloc[1] == "Unknown"


def test_remove_duplicates_catches_exact_and_near_duplicates(report):
    df = pd.DataFrame({
        "company": ["Acme Corp", "Acme Corp", "Acme Corp"],
        "contact_date": ["2024-01-15", "2024-01-15", "2024-01-15"],
        "other": ["a", "a", "b"],  # row 0/1 exact dup, row 2 differs only in 'other' -> near-dup on key fields
    })
    result = remove_duplicates(df, report)
    assert len(result) == 1


def test_flag_missing_critical_marks_rows_without_dropping(report):
    df = pd.DataFrame({
        "company": ["Acme Corp", None],
        "contact_date": ["2024-01-15", "2024-02-01"],
    })
    result = flag_missing_critical(df, report)
    assert len(result) == 2  # nothing dropped
    assert result["needs_review"].tolist() == [False, True]
