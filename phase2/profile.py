"""LA-1: initial profile of the four raw sources (Task 1).

Run from the repository root:
    python phase2/profile.py                 # full data
    python phase2/profile.py --scale sample  # sample data

Reads the sources with phase2/load.py (values unchanged) and writes:
    reports/profile_fields.csv      one row per source, entity and field:
                                    inferred type, missing count, example value
    reports/profile_entities.csv    one row per source and entity: records,
                                    fields, missing cells, exact duplicate rows
The raw files are never modified.
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from phase2.load import TRACKING_COLUMNS, load_all  # noqa: E402

# Markers that mean "no value" in at least one source (checked after trimming, any case).
MISSING = {"", "null", "n/a", "na", "-", "?", "none"}

PATTERNS = [
    ("integer", re.compile(r"^-?\d+$")),
    ("decimal", re.compile(r"^-?\d+[.,]\d+$")),
    ("date", re.compile(r"^(\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4}|\d{2}/\d{2}/\d{4})$")),
    ("timestamp", re.compile(
        r"^(\d{4}-\d{2}-\d{2}[ T]\d{1,2}:\d{2}(:\d{2})?([+-]\d{2}:\d{2})?"
        r"|\d{2}\.\d{2}\.\d{4} \d{1,2}:\d{2}"
        r"|\d{2}/\d{2}/\d{4} \d{1,2}:\d{2}( [AP]M)?)$")),
]


def is_missing(value):
    return value is None or str(value).strip().lower() in MISSING


def infer_type(values):
    """First type that at least 90% of the non-missing values match, else text."""
    present = [str(v).strip() for v in values if not is_missing(v)]
    if not present:
        return "empty"
    for name, pattern in PATTERNS:
        if sum(bool(pattern.match(v)) for v in present) >= 0.9 * len(present):
            return name
    return "text"


def profile(data):
    fields, entities = [], []
    for source, tables in sorted(data.items()):
        for entity, frame in sorted(tables.items()):
            columns = [c for c in frame.columns if c not in TRACKING_COLUMNS]
            missing_cells = 0
            for column in columns:
                values = frame[column].tolist()
                missing = sum(is_missing(v) for v in values)
                missing_cells += missing
                example = next((str(v) for v in values if not is_missing(v)), "")
                fields.append({"source": source, "entity": entity, "field": column,
                               "inferred_type": infer_type(values), "missing": missing,
                               "example": example[:40]})
            body = frame[columns].astype(str).apply(lambda s: s.str.strip())
            entities.append({"source": source, "entity": entity, "records": len(frame),
                             "fields": len(columns), "missing_cells": missing_cells,
                             "exact_duplicates": int(body.duplicated().sum())})
    return pd.DataFrame(fields), pd.DataFrame(entities)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", choices=("full", "sample"), default="full")
    args = parser.parse_args()
    raw_dir = ROOT / "data" / "raw" / args.scale
    out = ROOT / "reports"
    data = load_all(raw_dir, out / f"malformed_records_{args.scale}.csv")
    fields, entities = profile(data)
    fields.to_csv(out / "profile_fields.csv", index=False, lineterminator="\n")
    entities.to_csv(out / "profile_entities.csv", index=False, lineterminator="\n")
    print(entities.groupby("source")[["records", "missing_cells", "exact_duplicates"]].sum())
    print(f"Totals: {entities['records'].sum():,} records, "
          f"{entities['exact_duplicates'].sum():,} exact duplicate rows")


if __name__ == "__main__":
    main()