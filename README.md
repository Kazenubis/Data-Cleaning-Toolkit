# Data Cleaning Toolkit

Turns a messy raw spreadsheet export into a clean, structured file — plus a plain-language report of exactly what was changed, so the person receiving it doesn't have to just trust the output blindly.

## Features

- Deduplication: catches both exact duplicate rows and near-duplicates (same record, inconsistently formatted — `"Acme Corp"` vs `"acme corp "`)
- Date standardization: parses multiple real-world formats (`01/15/2024`, `2024.05.19`, `04-11-2024`, etc.) into consistent ISO dates
- Text normalization: trims whitespace and standardizes casing — while correctly preserving letter-acronyms like **LLC** that naive title-casing mangles into "Llc"
- Phone number standardization to a single `(XXX) XXX-XXXX` format
- Inconsistent Yes/Y/1/TRUE-style values standardized to a clean Yes/No
- **Missing values are never silently guessed.** Critical fields (company, contact date) missing data get flagged in a `needs_review` column for a human decision; non-critical gaps get an explicit "Unknown" rather than a blank cell
- Every cleaning step logs what it did — the output file includes a full **Cleaning Report** sheet alongside the cleaned data
- 29 passing tests covering every cleaning function individually

## Tech Stack

Python 3 · pandas · openpyxl · pytest

## Getting Started


```bash
git clone https://github.com/Kazenubis/Data-Cleaning-Toolkit.git
cd Data-Cleaning-Toolkit
pip install -r requirements.txt
python data_cleaner.py raw_customer_export.xlsx
```

Produces `raw_customer_export_cleaned.xlsx` with two sheets: **Cleaned Data** and **Cleaning Report**.

Run the tests with:

```bash
PYTHONPATH=. python -m pytest tests/ -v
```

## What I Learned

The most useful bug I found wasn't in the logic — it was in a "fix" I'd already shipped. Python's `.str.title()` mangles acronyms like "LLC" into "Llc", so I added a pass to restore common corporate abbreviations to uppercase. Testing it against a wider sample caught that the fix over-corrected: "Corp" and "Inc" are conventionally *mixed-case* ("Corp.", "Inc."), not all-caps, so forcing them uppercase turned correctly-formatted text into incorrectly-formatted text. The final version only restores true letter-acronyms (LLC, LLP) and leaves word-abbreviations alone — a good reminder that a data-cleaning fix needs the same scrutiny as the mess it's fixing, not just a plausible-looking regex.

The other deliberate design choice: missing data in a critical field is flagged, never filled with a guess. It would be easy to silently drop incomplete rows or backfill a placeholder date — but for real business data, a human making that call beats an automated guess baked into a "clean" file.

## Design Notes

- **Report generation is a first-class part of the pipeline**, not a side effect — `CleaningReport` collects a log entry from every transformation, written to its own sheet in the output file.
- **Every cleaning function takes and returns a `pandas.Series`**, kept independently testable and composable rather than one large cleaning script.
- Sample raw data (`raw_customer_export.xlsx`) is included and deliberately messy, so the tool's behavior is visible without needing an external dataset.
