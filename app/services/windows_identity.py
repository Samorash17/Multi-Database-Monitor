"""Windows process identity used for SQL Trusted Connection."""

import os


def current_windows_account():
    domain = (os.environ.get("USERDOMAIN") or "").strip()
    user = (os.environ.get("USERNAME") or "").strip()
    if domain and user:
        return f"{domain}\\{user}"
    return user or "unknown"


def accounts_match(expected, actual=None):
    expected = (expected or "").strip().lower()
    actual = (actual or current_windows_account()).strip().lower()
    if not expected or not actual:
        return False
    return expected == actual or actual.endswith("\\" + expected.split("\\")[-1])
