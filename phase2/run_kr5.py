"""Run KR-5 Phase 2 queries read-only and save full CSVs plus a short preview.

From the repository root: python phase2/run_kr5.py
Separate SQL files live in sql/kr5/. Existing results are never overwritten.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import psycopg
from pipeline.import_db import connect

QUERIES = (11, 13, 15, 20)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'reports/phase1_reruns')
    parser.add_argument('--preview-rows', type=int, default=10)
    args = parser.parse_args()
    if args.preview_rows < 1:
        parser.error('--preview-rows must be positive')
    paths = {n: args.output_dir / f'q{n:02}_phase2.csv' for n in QUERIES}
    summary_path = args.output_dir / 'kr5_summary.csv'
    if any(p.exists() for p in [*paths.values(), summary_path]):
        parser.error('KR-5 results already exist. Use a new --output-dir to preserve them.')
    try:
        results = []
        with connect() as conn:
            conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            conn.read_only = True
            if conn.info.dbname != 'hospital_phase2':
                raise ValueError('Expected hospital_phase2')
            with conn.cursor() as cur:
                # A session display setting, not a change to stored data.
                cur.execute("SET LOCAL TIME ZONE 'UTC'")
                for n in QUERIES:
                    query = (ROOT / f'sql/kr5/query{n}.sql').read_text(encoding='utf-8-sig')
                    cur.execute(query)
                    if cur.description is None:
                        raise ValueError(f'Q{n} returned no result set')
                    results.append((n, [c.name for c in cur.description], cur.fetchall()))
        args.output_dir.mkdir(parents=True, exist_ok=True)
        summaries = []
        for n, columns, rows in results:
            with paths[n].open('x', encoding='utf-8', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(columns)
                writer.writerows(rows)
            print(f'\nQ{n}: {len(rows):,} result rows')
            console = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
            console.writerow(columns)
            console.writerows(rows[:args.preview_rows])
            if len(rows) > args.preview_rows:
                print(f'Preview: first {args.preview_rows} rows. Full result: {paths[n]}')
            else:
                print(f'Saved: {paths[n]}')
            metric, value = '', ''
            if n == 11:
                index = columns.index('total_radiology_examinations')
                metric, value = 'total_examinations', sum(row[index] for row in rows)
                print(f'Total examinations: {value}')
                print(f'Patients with zero examinations: {sum(row[index] == 0 for row in rows)}')
            elif n == 15:
                index = columns.index('total_transfers')
                metric, value = 'total_transfers', sum(row[index] for row in rows)
                print(f'Total transfers: {value}')
                print(f'Patients with zero transfers: {sum(row[index] == 0 for row in rows)}')
            summaries.append((f'Q{n}', len(rows), metric, value))
        with summary_path.open('x', encoding='utf-8', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(('query', 'result_rows', 'metric', 'value'))
            writer.writerows(summaries)
        print(f'\nSummary: {summary_path}')
        print('Completed using a read-only transaction with UTC display. No stored data changed.')
    except psycopg.Error as error:
        print(f'Database query failed (SQLSTATE {error.sqlstate or "unavailable"}). '
              'Check the connection and schema locally.', file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f'KR-5 stopped: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
