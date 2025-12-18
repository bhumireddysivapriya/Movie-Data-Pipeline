"""
run_queries.py
Simple utility to execute the SQL statements in `queries.sql` against the database
configured by `DB_URL` in the `.env` file and print results to stdout.

Usage:
  python run_queries.py           # run all queries in file
  python run_queries.py 2         # run only query index 2 (1-based)
"""
import os
import sys
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
DB_URL = os.getenv("DB_URL", "sqlite:///movies.db")
SQL_FILE = "queries.sql"


def load_statements(path: str):
    sql = open(path, "r", encoding="utf-8").read()
    # split on semicolons; keep statements that have non-whitespace
    statements = [s.strip() for s in sql.split(";") if s.strip()]
    return statements


def print_results(result):
    # result is a SQLAlchemy Result
    rows = result.mappings().all()
    if not rows:
        print("(no rows)")
        return
    # print header
    keys = rows[0].keys()
    print("\t".join(keys))
    for r in rows:
        print("\t".join(str(r[k]) if r[k] is not None else "" for k in keys))


def main():
    args = sys.argv[1:]
    stmt_index = None
    if args:
        try:
            stmt_index = int(args[0]) - 1
        except ValueError:
            print("Argument must be an integer (1-based index of query).")
            return

    if not os.path.exists(SQL_FILE):
        print(f"SQL file not found: {SQL_FILE}")
        return

    statements = load_statements(SQL_FILE)
    if stmt_index is not None:
        if stmt_index < 0 or stmt_index >= len(statements):
            print(f"Query index out of range (1..{len(statements)})")
            return
        statements = [statements[stmt_index]]

    engine = create_engine(DB_URL)
    with engine.begin() as conn:
        for i, stmt in enumerate(statements, start=1):
            print(f"--- Query {i} ---")
            try:
                result = conn.execute(text(stmt))
            except Exception as e:
                print("Error executing statement:", e)
                continue
            # Only attempt to fetch rows if statement returns rows
            try:
                # Some statements may not return rows; use result.keys() to check
                if result.returns_rows:
                    print_results(result)
                else:
                    print(f"OK: {result.rowcount} rows affected")
            except Exception as e:
                print("Error reading results:", e)


if __name__ == '__main__':
    main()
