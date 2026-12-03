"""Online Lottery System (OLS) - database initialisation script.

Usage (PowerShell):
    python init_db.py              # create ols_db, tables and sample data
    python init_db.py --reset      # DROP ols_db first, then recreate everything
    python init_db.py --no-sample  # create tables only
"""
import argparse
import re
import sys
from pathlib import Path

import pymysql

from config import Config
from db import get_connection

BASE_DIR = Path(__file__).resolve().parent


def split_sql(text):
    """Split a .sql file into single statements (ignores '--' comment lines)."""
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("--")]
    return [part.strip() for part in "\n".join(lines).split(";") if part.strip()]


def run_sql_file(cursor, path):
    for statement in split_sql(path.read_text(encoding="utf-8")):
        head = statement.upper()
        # The database is created/selected by initialize() using OLS_DB_NAME.
        if head.startswith("CREATE DATABASE") or head.startswith("USE "):
            continue
        cursor.execute(statement)


def initialize(reset=False, with_sample=True):
    name = Config.DB_NAME
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("OLS_DB_NAME may only contain letters, digits and underscores.")
    conn = get_connection(database=False)
    try:
        with conn.cursor() as cur:
            if reset:
                cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute(f"USE `{name}`")
            run_sql_file(cur, BASE_DIR / "schema.sql")
            if with_sample:
                run_sql_file(cur, BASE_DIR / "sample_data.sql")
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Initialise the OLS database.")
    parser.add_argument("--reset", action="store_true", help="drop the database first")
    parser.add_argument("--no-sample", action="store_true", help="skip sample data")
    args = parser.parse_args()
    try:
        initialize(reset=args.reset, with_sample=not args.no_sample)
    except pymysql.MySQLError as exc:
        print(f"[OLS] Database error: {exc}")
        print("Check that MySQL is running and that OLS_DB_HOST, OLS_DB_PORT,")
        print("OLS_DB_USER and OLS_DB_PASSWORD are set correctly.")
        sys.exit(1)
    print(f"[OLS] Database '{Config.DB_NAME}' is ready.")
    if not args.no_sample:
        print("[OLS] Sample logins: admin@ols.local / Admin@123 , alice@example.com / User@1234")


if __name__ == "__main__":
    main()
