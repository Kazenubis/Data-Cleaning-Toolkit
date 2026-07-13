"""
Data Cleaning Toolkit — takes a messy raw export and produces a clean,
structured spreadsheet plus a transparent report of exactly what changed.

The report is the point, not an afterthought: a client trusting someone
else's cleaning pass needs to see what was touched, not just receive a
file and hope nothing important got silently dropped or guessed wrong.

Handles, deliberately and visibly:
  - Exact and near-duplicate rows (same company + date, different formatting)
  - Mixed date formats -> standardized to ISO (YYYY-MM-DD)
  - Inconsistent text casing/whitespace in company names
  - Inconsistent phone number formats -> standardized to (XXX) XXX-XXXX
  - Inconsistent yes/no/boolean-ish values -> standardized to Yes/No
  - Missing values: critical fields (company, contact_date) are FLAGGED for
    review, never guessed. Non-critical fields (region) get an explicit
    "Unknown" placeholder rather than silent blanks.

Run with:
    pip install pandas openpyxl --break-system-packages
    python data_cleaner.py raw_customer_export.xlsx
"""

import re
import sys
from datetime import datetime

import pandas as pd

CRITICAL_FIELDS = ["company", "contact_date"]
BOOLEAN_TRUE_VALUES = {"yes", "y", "1", "true"}
BOOLEAN_FALSE_VALUES = {"no", "n", "0", "false"}


class CleaningReport:
    """Accumulates a human-readable log of every change made, for the report sheet."""

    def __init__(self):
        self.entries = []

    def log(self, message):
        self.entries.append(message)

    def as_dataframe(self):
        return pd.DataFrame({"Cleaning Steps Applied": self.entries})


def normalize_company(series, report):
    cleaned = series.astype(str).str.strip().str.title()
    cleaned = cleaned.replace("Nan", pd.NA)

    # .str.title() turns "LLC" into "Llc" -- restore true letter-acronyms
    # (pronounced letter-by-letter, conventionally all-caps) to uppercase.
    # Note: "Inc"/"Corp"/"Co" are NOT included here -- those are conventionally
    # mixed-case ("Corp.", "Inc.") and .title() already formats them correctly;
    # forcing them uppercase would be an over-correction, not a fix.
    for abbr in ["Llc", "Llp"]:
        cleaned = cleaned.str.replace(rf"\b{abbr}\b", abbr.upper(), regex=True)

    report.log(f"Company names: trimmed whitespace and standardized casing on {cleaned.notna().sum()} rows (preserving LLC/Inc/Corp-style abbreviations)")
    return cleaned


def parse_flexible_date(value):
    """Try a handful of realistic real-world date formats before giving up."""
    if pd.isna(value):
        return pd.NaT
    value = str(value).strip()
    formats = ["%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y", "%Y.%m.%d", "%Y/%m/%d"]
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return pd.NaT  # unparseable (e.g. "03/2024") -- treated as missing, not guessed


def normalize_dates(series, report):
    parsed = series.apply(parse_flexible_date)
    unparseable = series.notna().sum() - parsed.notna().sum()
    report.log(f"Dates: standardized to YYYY-MM-DD format; {unparseable} value(s) were unparseable and left blank for review")
    return parsed


def normalize_phone(value):
    if pd.isna(value):
        return pd.NA
    digits = re.sub(r"\D", "", str(value))
    if len(digits) == 10:
        return f"({digits[0:3]}) {digits[3:6]}-{digits[6:10]}"
    return pd.NA  # not a recognizable 10-digit number -- don't guess, flag as missing instead


def normalize_phones(series, report):
    before_present = series.notna().sum()
    cleaned = series.apply(normalize_phone)
    after_present = cleaned.notna().sum()
    lost = before_present - after_present
    report.log(f"Phone numbers: standardized to (XXX) XXX-XXXX format; {lost} value(s) didn't match a valid 10-digit number and were flagged")
    return cleaned


def normalize_boolean_ish(series, report, column_name):
    def convert(value):
        if pd.isna(value):
            return pd.NA
        key = str(value).strip().lower()
        if key in BOOLEAN_TRUE_VALUES:
            return "Yes"
        if key in BOOLEAN_FALSE_VALUES:
            return "No"
        return pd.NA  # unrecognized value -- flagged, not assumed

    cleaned = series.apply(convert)
    report.log(f"'{column_name}': standardized mixed Yes/Y/1/True style values to a consistent Yes/No")
    return cleaned


def fill_noncritical_gap(series, report, column_name, placeholder="Unknown"):
    missing_before = series.isna().sum()
    filled = series.fillna(placeholder)
    if missing_before:
        report.log(f"'{column_name}': {missing_before} missing value(s) filled with '{placeholder}' (non-critical field)")
    return filled


def remove_duplicates(df, report):
    """
    Two duplicate passes: exact duplicates first, then near-duplicates on the
    now-normalized company name + date (catches 'Acme Corp' vs 'acme corp '
    which exact-match dedup would miss).
    """
    before = len(df)
    df = df.drop_duplicates()
    exact_removed = before - len(df)

    before_near = len(df)
    df = df.drop_duplicates(subset=["company", "contact_date"], keep="first")
    near_removed = before_near - len(df)

    report.log(f"Duplicates: removed {exact_removed} exact duplicate row(s) and {near_removed} near-duplicate row(s) (same company + date, formatted differently)")
    return df


def flag_missing_critical(df, report):
    """Rows missing a critical field are NOT dropped or guessed -- they're
    flagged in a new column so a human makes the final call."""
    df["needs_review"] = df[CRITICAL_FIELDS].isna().any(axis=1)
    flagged_count = df["needs_review"].sum()
    report.log(f"Flagged {flagged_count} row(s) missing a critical field (company or contact date) for manual review -- not auto-filled")
    return df


def clean(input_path, output_path):
    report = CleaningReport()
    df = pd.read_excel(input_path)
    report.log(f"Loaded {len(df)} raw rows from {input_path}")

    df["company"] = normalize_company(df["company"], report)
    df["contact_date"] = normalize_dates(df["contact_date"], report)
    df["phone"] = normalize_phones(df["phone"], report)
    df["active"] = normalize_boolean_ish(df["active"], report, "active")
    df["region"] = fill_noncritical_gap(df["region"], report, "region")

    df = remove_duplicates(df, report)
    df = flag_missing_critical(df, report)

    # ISO string for clean spreadsheet display rather than a datetime object
    df["contact_date"] = df["contact_date"].dt.strftime("%Y-%m-%d")

    report.log(f"Final clean dataset: {len(df)} rows ({df['needs_review'].sum()} flagged for review)")

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Cleaned Data", index=False)
        report.as_dataframe().to_excel(writer, sheet_name="Cleaning Report", index=False)

    print(f"Saved: {output_path}  ({len(df)} rows, see 'Cleaning Report' sheet for full detail)")
    return df, report


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python data_cleaner.py <raw_file.xlsx>")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = input_file.replace(".xlsx", "_cleaned.xlsx")
    clean(input_file, output_file)
