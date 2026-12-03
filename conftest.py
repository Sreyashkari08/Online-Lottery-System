"""Test configuration for Online Lottery System (OLS).

Tests use a separate database (ols_test_db) so the real ols_db is never touched.
"""
import os
import sys
from pathlib import Path

os.environ["OLS_DB_NAME"] = "ols_test_db"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
