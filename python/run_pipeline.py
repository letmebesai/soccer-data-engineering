"""Build or validate the soccer warehouse from the seven raw tables."""
import argparse
from pathlib import Path

from load_raw import connect

SQL = Path(__file__).resolve().parents[1] / "sql"
CHECKS = (5, 11, 15)
BUILD = (3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15)


def validate(row):
    for name, value in row.items():
        if name.endswith("_status") and value != "PASS":
            raise RuntimeError(f"Failed check: {row}")
        if name.endswith("_issues") or name in {"failed_rows", "duplicate_keys", "duplicate_rows"}:
            if value != 0:
                raise RuntimeError(f"Data quality error: {row}")
        if name in {"source_rows", "warehouse_rows", "actual_rows", "metric_value"} and not value:
            raise RuntimeError(f"Empty result: {row}")


def run(cursor, steps):
    for number in steps:
        script, = SQL.glob(f"{number:02d}_*.sql")
        print(script.name, flush=True)
        cursor.execute(script.read_text(encoding="utf-8-sig"))
        while True:
            if cursor.with_rows:
                rows = cursor.fetchall()
                if number in CHECKS:
                    for row in rows:
                        validate(row)
                if rows and len(rows) <= 11:
                    for row in rows:
                        print(row)
            if not cursor.nextset():
                break
    print("All validation checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true",
                        help="Drop and rebuild staging and warehouse tables in soccer_dw")
    args = parser.parse_args()
    with connect() as db, db.cursor(dictionary=True) as cursor:
        if not args.rebuild:
            cursor.execute("SET SESSION TRANSACTION READ ONLY")
        run(cursor, BUILD if args.rebuild else CHECKS)
