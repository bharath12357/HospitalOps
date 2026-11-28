"""
HospitalOps - run every query in a .sql file against data/hospitalops.db and
print the results as tables (no extra software needed).

Run:  python scripts\\run_sql.py sql\\basic_queries.sql
      python scripts\\run_sql.py sql\\advanced_queries.sql
"""
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "hospitalops.db"


def split_statements(sql_text):
    title, statements, buf = None, [], []
    for line in sql_text.splitlines():
        m = re.match(r"--\s*(Q\d+\..*)", line)
        if m:
            title = m.group(1)
        if line.strip().startswith("--") or not line.strip():
            continue
        buf.append(line)
        if line.rstrip().endswith(";"):
            statements.append((title, "\n".join(buf)))
            buf = []
    return statements


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts\\run_sql.py sql\\basic_queries.sql")
        sys.exit(1)
    path = Path(sys.argv[1])
    conn = sqlite3.connect(DB)
    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 20)
    for title, stmt in split_statements(path.read_text(encoding="utf-8")):
        print("\n" + "=" * 80 + f"\n{title}\n" + "=" * 80)
        print(pd.read_sql_query(stmt, conn).to_string(index=False))
    conn.close()


if __name__ == "__main__":
    main()
