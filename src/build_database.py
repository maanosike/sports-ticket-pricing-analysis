"""Load raw CSVs into a SQLite database using sql/01_schema.sql.

Run:  python src/build_database.py
"""
from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "ticketing.db"

LOAD_ORDER = ["sections", "opponents", "events", "season_tickets",
              "event_section_pricing", "ticket_orders", "resale_snapshot"]


def main() -> None:
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "01_schema.sql").read_text())
    for table in LOAD_ORDER:
        df = pd.read_csv(RAW / f"{table}.csv")
        for col in ("is_rival", "is_holiday_period"):
            if col in df:
                df[col] = df[col].astype(int)
        df.to_sql(table, con, if_exists="append", index=False)
        print(f"loaded {table:<24} {len(df):>9,} rows")

    # data-quality checks: fail loudly if something is off
    checks = {
        "oversold event-sections": """
            SELECT COUNT(*) FROM v_event_section_performance
            WHERE single_tickets_sold > single_ticket_inventory""",
        "orders priced off list": """
            SELECT COUNT(*) FROM ticket_orders t
            JOIN event_section_pricing p USING (event_id, section_id)
            WHERE t.unit_price <> p.list_price""",
        "capacity mismatch": """
            SELECT COUNT(*) FROM (SELECT SUM(capacity) c FROM sections) WHERE c <> 14500""",
    }
    for name, q in checks.items():
        n = con.execute(q).fetchone()[0]
        assert n == 0, f"Data quality check failed: {name} ({n})"
        print(f"check ok: {name}")
    con.close()
    print(f"database written to {DB.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
