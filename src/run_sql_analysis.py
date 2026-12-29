"""Run every query in sql/analysis/ and save the results to outputs/sql_results/.

Run:  python src/run_sql_analysis.py
"""
from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "ticketing.db"
OUT = ROOT / "outputs" / "sql_results"
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    con = sqlite3.connect(DB)
    for path in sorted((ROOT / "sql" / "analysis").glob("*.sql")):
        df = pd.read_sql(path.read_text(), con)
        df.to_csv(OUT / f"{path.stem}.csv", index=False)
        print(f"\n=== {path.stem} ({len(df)} rows) ===")
        print(df.head(12).to_string(index=False))
    con.close()


if __name__ == "__main__":
    main()
