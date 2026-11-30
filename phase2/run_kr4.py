"""Run KR-4's three SELECT queries and export their results without changing data.

From the repository root: python phase2/run_kr4.py
The connection uses the existing .env through pipeline.import_db.connect.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import psycopg
from pipeline.import_db import connect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports/task6/kr4")
    args = parser.parse_args()
    sql_path = ROOT / "sql/task6_queries_kr4.sql"
    outputs = [args.output_dir / f"task6_q{i}.csv" for i in (1, 2, 3)]
    if any(path.exists() for path in outputs):
        parser.error("Results already exist. Use a new --output-dir to preserve the previous run.")
    try:
        query_text = sql_path.read_text(encoding="utf-8-sig")
        results = []
        with connect() as conn:
            conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            conn.read_only = True
            if conn.info.dbname != "hospital_phase2":
                raise ValueError("Expected hospital_phase2")
            with conn.cursor() as cur:
                cur.execute(query_text, prepare=False)
                while True:
                    if cur.description is not None:
                        results.append(([column.name for column in cur.description], cur.fetchall()))
                    if not cur.nextset():
                        break
        if len(results) != 3:
            raise ValueError(f"Expected three result sets, received {len(results)}")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for i, (path, (columns, rows)) in enumerate(zip(outputs, results), 1):
            with path.open("x", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(columns)
                writer.writerows(rows)
            print(f"\nTask 6 Query {i}: {len(rows)} result rows")
            console = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
            console.writerow(columns)
            console.writerows(rows)
            print(f"Saved: {path}")
        print("\nCompleted using a read-only transaction. No database records were changed.")
    except psycopg.Error as error:
        print(f"Database query failed (SQLSTATE {error.sqlstate or 'unavailable'}). "
              "Check the .env locally and confirm the schema matches the team database.",
              file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"KR-4 stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
