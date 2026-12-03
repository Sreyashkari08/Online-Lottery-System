"""Online Lottery System (OLS) - central configuration.

All settings come from environment variables so that no credentials are
hard-coded anywhere else in the project.
"""
import os
from datetime import timedelta


class Config:
    # Database settings (used only by db.py and init_db.py)
    DB_HOST = os.environ.get("OLS_DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("OLS_DB_PORT", "3306"))
    DB_USER = os.environ.get("OLS_DB_USER", "root")
    DB_PASSWORD = os.environ.get("OLS_DB_PASSWORD", "")
    DB_NAME = os.environ.get("OLS_DB_NAME", "ols_db")

    # Flask settings
    SECRET_KEY = os.environ.get("OLS_SECRET_KEY", "ols-development-key-change-me")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    CSRF_ENABLED = True
