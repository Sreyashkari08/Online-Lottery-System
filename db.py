"""Online Lottery System (OLS) - database connection helpers (PyMySQL)."""
from contextlib import contextmanager

import pymysql
from flask import g
from pymysql.cursors import DictCursor

from config import Config


def get_connection(database=True):
    """Open a new MySQL connection. Pass database=False to connect without
    selecting a database (used by init_db.py before ols_db exists)."""
    options = dict(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
        connect_timeout=5,
    )
    if database:
        options["database"] = Config.DB_NAME
    return pymysql.connect(**options)


def get_db():
    """Return one connection per request (stored on flask.g)."""
    if "db" not in g:
        g.db = get_connection()
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query_all(sql, params=()):
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    conn.commit()  # ends the read transaction so later reads see fresh data
    return rows


def query_one(sql, params=()):
    rows = query_all(sql, params)
    return rows[0] if rows else None


@contextmanager
def transaction():
    """Run several statements as one unit: commit on success, roll back on error."""
    conn = get_db()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def execute(sql, params=()):
    """Run a single INSERT/UPDATE/DELETE and return the new row id."""
    with transaction() as cur:
        cur.execute(sql, params)
        return cur.lastrowid
