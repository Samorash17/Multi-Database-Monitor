import os
import sys
from pathlib import Path

import oracledb
import psycopg2
import pyodbc

_vendor = Path(__file__).resolve().parents[1] / "vendor"
if _vendor.is_dir():
    vendor_path = str(_vendor)
    if vendor_path not in sys.path:
        sys.path.insert(0, vendor_path)

import pymysql

from app.services.windows_identity import current_windows_account
from app.settings import server_by_key

# Detail pages can wait longer; dashboard status probes use STATUS_CONNECT_TIMEOUT.
CONNECT_TIMEOUT = int(os.getenv("SQL_CONNECT_TIMEOUT", "15"))
STATUS_CONNECT_TIMEOUT = int(os.getenv("STATUS_CONNECT_TIMEOUT", "10"))
REMOTE_CONNECT_TIMEOUT = int(os.getenv("REMOTE_SQL_CONNECT_TIMEOUT", "25"))


def format_hms(seconds):
    """Duration as HH:MM:SS. Hours keep growing past 24."""
    if hasattr(seconds, "total_seconds"):
        seconds = seconds.total_seconds()
    try:
        seconds = int(float(seconds or 0))
    except (TypeError, ValueError):
        seconds = 0
    if seconds < 0:
        seconds = 0
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _odbc(value):
    text = "" if value is None else str(value)
    if any(char in text for char in ";{}="):
        return "{" + text.replace("}", "}}") + "}"
    return text


def _sql_targets(cfg):
    """Candidate SERVER= values — short name, optional port, optional FQDN.

    Remote hosts (remote=True) prefer FQDN + port 1433 first so we
    do not burn the timeout on short-name / SQL Browser attempts.
    """
    host = str(cfg["sqlname"]).strip()
    port = cfg.get("port")
    remote = bool(cfg.get("remote"))
    suffix = (os.getenv("MSSQL_DNS_SUFFIX") or "").strip(".")

    hosts = []
    short = host.split(".", 1)[0]
    fqdn = host if "." in host else (f"{host}.{suffix}" if suffix else host)

    if remote:
        # FQDN first, then short name.
        hosts.append(fqdn)
        if short.lower() != fqdn.lower():
            hosts.append(short)
    else:
        hosts.append(host)
        if "." not in host and suffix:
            hosts.append(f"{host}.{suffix}")
        elif "." in host and short.lower() != host.lower():
            hosts.append(short)

    port_num = None
    if port not in (None, "", 0, "0"):
        port_num = str(port)
    elif cfg.get("try_default_port"):
        port_num = "1433"

    targets = []
    # For remote: try host,port before bare host (SQL Browser often blocked).
    name_order = hosts
    for name in name_order:
        odbc_name = _odbc(name)
        if remote and port_num:
            targets.append(f"{odbc_name},{port_num}")
            targets.append(odbc_name)
        else:
            targets.append(odbc_name)
            if port_num:
                targets.append(f"{odbc_name},{port_num}")

    # Preserve order, drop duplicates.
    seen = set()
    ordered = []
    for item in targets:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(item)
    return ordered


def _connect_wait(cfg, timeout):
    if timeout is not None:
        wait = int(timeout)
        if cfg.get("remote"):
            return max(wait, min(REMOTE_CONNECT_TIMEOUT, 20))
        return wait
    if cfg.get("remote"):
        return REMOTE_CONNECT_TIMEOUT
    return CONNECT_TIMEOUT


def _sql_conn_str(target, database, wait, *, encrypt="yes", multi_subnet=False):
    parts = [
        "DRIVER={ODBC Driver 17 for SQL Server};",
        f"SERVER={target};",
        f"DATABASE={_odbc(database)};",
        "Trusted_Connection=yes;",
        f"Encrypt={encrypt};",
        "TrustServerCertificate=yes;",
        f"Connection Timeout={wait};",
        f"Login Timeout={wait};",
    ]
    if multi_subnet:
        parts.insert(-2, "MultiSubnetFailover=yes;")
    return "".join(parts)


def get_sql_connection(server, database="master", timeout=None):
    """Connect with Windows Trusted Connection (process identity).

    Do not rewrite network/timeout failures as an account-mismatch message.
    Some hosts need port or FQDN retries even when the login exists.
    """
    if isinstance(server, dict):
        cfg = server
    else:
        cfg = server_by_key(server)
        if cfg is None:
            raise ValueError(f"Unknown SQL Server '{server}'")

    database = cfg.get("database", database)
    wait = _connect_wait(cfg, timeout)
    multi_subnet = bool(cfg.get("multi_subnet_failover"))
    encrypt_modes = ["yes"]
    if cfg.get("encrypt_fallback"):
        encrypt_modes.append("no")

    errors = []
    for target in _sql_targets(cfg):
        for encrypt in encrypt_modes:
            conn_str = _sql_conn_str(
                target,
                database,
                wait,
                encrypt=encrypt,
                multi_subnet=multi_subnet,
            )
            try:
                return pyodbc.connect(conn_str, timeout=wait)
            except Exception as exc:
                errors.append((target, encrypt, exc))

    actual = current_windows_account()
    last = errors[-1][2]
    detail = "; ".join(
        f"{target} (Encrypt={encrypt}): {exc}" for target, encrypt, exc in errors[-3:]
    )
    raise RuntimeError(
        f"Could not open Trusted Connection to '{cfg.get('name')}' "
        f"as Windows user '{actual}'. Tried: {detail}"
    ) from last


def _monitor_password(server_cfg):
    """Password from the server config (.env)."""
    if server_cfg.get("password"):
        return server_cfg["password"]
    kind = server_cfg.get("type") or "database"
    if kind == "oracle":
        raise RuntimeError(
            "ORACLE_PASSWORD is not set. Add ORACLE_PASSWORD to .env."
        )
    if kind == "postgres":
        raise RuntimeError(
            "PG_PASSWORD is not set. Add PG_PASSWORD to .env."
        )
    if kind == "mysql":
        raise RuntimeError(
            "MYSQL_PASSWORD is not set. Add MYSQL_USER and MYSQL_PASSWORD to .env."
        )
    raise RuntimeError(
        f"No password configured for {server_cfg.get('name') or kind}."
    )


def get_pg_connection(server_cfg, timeout=None):
    wait = CONNECT_TIMEOUT if timeout is None else int(timeout)
    return psycopg2.connect(
        host=server_cfg["sqlname"],
        port=server_cfg.get("port", 5432),
        database=server_cfg.get("database", "postgres"),
        user=server_cfg.get("username") or "",
        password=_monitor_password(server_cfg),
        sslmode="require",
        connect_timeout=wait,
    )


def get_mysql_connection(server_cfg, timeout=None):
    wait = CONNECT_TIMEOUT if timeout is None else int(timeout)
    kwargs = {
        "host": server_cfg["sqlname"],
        "port": int(server_cfg.get("port") or 3306),
        "user": server_cfg.get("username") or "",
        "password": _monitor_password(server_cfg),
        "database": server_cfg.get("database") or "mysql",
        "connect_timeout": wait,
        "charset": "utf8mb4",
    }
    if str(server_cfg.get("ssl") or "").lower() in ("1", "true", "yes"):
        kwargs["ssl"] = {"check_hostname": False}
    return pymysql.connect(**kwargs)


def get_oracle_connection(server_cfg, timeout=None):
    wait = CONNECT_TIMEOUT if timeout is None else int(timeout)
    dsn = oracledb.makedsn(
        server_cfg["sqlname"],
        server_cfg.get("port", 1521),
        service_name=server_cfg["service_name"],
    )
    return oracledb.connect(
        user=server_cfg.get("username") or "",
        password=_monitor_password(server_cfg),
        dsn=dsn,
        tcp_connect_timeout=wait,
    )


if __name__ == "__main__":
    from datetime import timedelta

    assert format_hms(0) == "00:00:00"
    assert format_hms(None) == "00:00:00"
    assert format_hms(3661) == "01:01:01"
    assert format_hms(90061) == "25:01:01"
    assert format_hms(-5) == "00:00:00"
    assert format_hms(timedelta(hours=1, minutes=2, seconds=3)) == "01:02:03"
