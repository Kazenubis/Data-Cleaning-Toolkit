"""Generates a synthetic messy raw dataset to demonstrate the cleaner against.
Deliberately includes: exact + near-duplicates, mixed date formats, inconsistent
text casing/whitespace, inconsistent phone formats, inconsistent yes/no values,
and missing values in both a critical and a non-critical column.
"""
import pandas as pd

rows = [
    # (company, contact_date, phone, active, region, notes)
    ("Acme Corp", "01/15/2024", "555-201-3344", "Yes", "West", "Renewed contract"),
    ("acme corp ", "01/15/2024", "(555) 201-3344", "yes", "west", None),  # near-dup of row 1
    ("  Blue Ridge Textiles", "2024-02-03", "555.220.9981", "Y", "South", "New client"),
    ("Blue Ridge Textiles", "02/03/2024", "555-220-9981", "1", "South", "New client"),  # near-dup
    ("Cobalt Systems", "03/2024", None, "No", "East", None),  # malformed date, missing phone
    ("Delta Freight LLC", "04-11-2024", "555-330-2210", "no", "Midwest", "Cancelled"),
    ("Delta Freight LLC", "04-11-2024", "555-330-2210", "no", "Midwest", "Cancelled"),  # exact dup
    ("Evergreen Landscaping", "2024.05.19", "555 441 7723", "Yes", None, "Seasonal"),
    ("Fairview Dental", "06/02/2024", "555-552-9080", "TRUE", "South", None),
    ("GreenLeaf Foods", None, "555-663-1102", "yes", "West", "Missing contact date"),  # missing critical field
    ("Harbor Logistics", "07/22/2024", "555.774.4021", "0", "East", "Inactive account"),
    ("harbor logistics", "07/22/2024", "(555) 774-4021", "no", "east", "Inactive account"),  # near-dup
    ("Ivory Consulting", "08-09-2024", "555-885-3390", "Yes", "Midwest", None),
    ("Juniper Analytics", "2024/09/14", "5559964471", "Y", "West", "Trial extended"),
    ("Keystone Manufacturing", "10/01/2024", None, "No", "South", None),  # missing phone
]

df = pd.DataFrame(rows, columns=["company", "contact_date", "phone", "active", "region", "notes"])
df.to_excel("raw_customer_export.xlsx", index=False)
print(f"Built raw_customer_export.xlsx with {len(df)} rows")
