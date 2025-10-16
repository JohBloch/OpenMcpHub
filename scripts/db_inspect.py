"""Quick database inspection script.
Usage:
  python scripts/db_inspect.py
Optional env:
  DATABASE_URL=mysql+pymysql://user:pass@host:3306/mcphub
"""
import os
from sqlalchemy import create_engine, text

def main():
    url = os.getenv("DATABASE_URL", "mysql+pymysql://mcphub_user:mcphub_password@127.0.0.1:3306/mcphub")
    engine = create_engine(url)
    with engine.connect() as conn:
        print(f"Connected to: {url}")
        db = url.rsplit('/', 1)[-1]
        tables = conn.execute(text(f"SHOW TABLES FROM {db}"))
        names = [row[0] for row in tables]
        if not names:
            print("No tables found.")
            return
        print("Tables:")
        for n in names:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {n}")).scalar()
            print(f" - {n} (rows: {cnt})")

        # Show DDL for first few tables
        print("\nSample DDL (first up to 3 tables):")
        for n in names[:3]:
            ddl = conn.execute(text(f"SHOW CREATE TABLE {n}")).fetchone()[1]
            print(f"-- {n}\n{ddl}\n")

if __name__ == "__main__":
    main()