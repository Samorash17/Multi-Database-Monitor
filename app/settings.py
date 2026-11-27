import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SECRET_FIELDS = ("username", "password")


def _env(name, default=""):
    value = os.getenv(name)
    if value not in (None, ""):
        return value
    return default


# Branding and sign-in domain (set in .env).
APP_NAME = _env("APP_NAME", "Database Monitor")
ALLOWED_DOMAIN = _env("ALLOWED_DOMAIN", "example.com").lower().lstrip("@")

# Domain Windows account used for MSSQL (Trusted Connection / integrated auth).
MSSQL_WINDOWS_USER = _env("MSSQL_WINDOWS_USER", r"")
# PostgreSQL and Oracle log in with these username/password values from .env.
PG_USER = _env("PG_USER", _env("MONITOR_DB_USER"))
PG_PASSWORD = _env("PG_PASSWORD")
ORACLE_USER = _env("ORACLE_USER", _env("MONITOR_DB_USER"))
ORACLE_PASSWORD = _env("ORACLE_PASSWORD")
MYSQL_USER = _env("MYSQL_USER", _env("MONITOR_DB_USER"))
MYSQL_PASSWORD = _env("MYSQL_PASSWORD")


def _server(
    name,
    sqlname,
    kind,
    *,
    username=None,
    username_env=None,
    password_env=None,
    default_username="",
    **extra,
):
    """One monitored server. PostgreSQL and Oracle use username and password from .env."""
    entry = {
        "name": name,
        "sqlname": sqlname,
        "type": kind,
    }
    if username is not None:
        entry["username"] = username
    elif username_env:
        entry["username"] = _env(username_env, default_username)
    if password_env:
        entry["password"] = _env(password_env)
    entry.update(extra)
    return entry


def _sql_server(name, sqlname, **extra):
    # port omitted by default so ODBC resolves like SSMS (default instance / browser).
    return _server(
        name,
        sqlname,
        "mssql",
        username=MSSQL_WINDOWS_USER,
        database="master",
        **extra,
    )


# ---------------------------------------------------------------------------
# Monitored servers — replace the placeholder values below with your own.
#   name    = display name shown in the dashboard (any label you like)
#   sqlname = hostname / instance / FQDN the driver connects to
# ---------------------------------------------------------------------------

# All SQL Servers use Windows Trusted Connection (process identity).
# Optional flags:
#   custom_long_queries=True  -> adds the "Long Running Queries (> 1 hr)" page
#   multi_subnet_failover=True -> for Always On availability group listeners
#   port=1433, try_default_port=True, encrypt_fallback=True -> retry options
#   remote=True               -> try FQDN first (set MSSQL_DNS_SUFFIX in .env)
SQL_SERVERS = [
    _sql_server(
        "MSSQL-PROD-01",            # display name
        "sqlhost01",                # server / instance name
        custom_long_queries=True,
    ),
    _sql_server(
        "MSSQL-PROD-02",
        "sql-ag-listener01",        # availability group listener name
        multi_subnet_failover=True,
        custom_long_queries=True,
    ),
    _sql_server("MSSQL-PROD-03", "sqlhost03"),
    _sql_server(
        "MSSQL-PROD-04",
        "sqlhost04",
        port=1433,
        try_default_port=True,
        encrypt_fallback=True,
    ),
]

PG_SERVERS = [
    _server(
        "PG-PROD-01",
        _env("PG_HOST_1", "pg-server-01.postgres.database.azure.com"),
        "postgres",
        username=PG_USER,
        password_env="PG_PASSWORD",
        port=5432,
        database=_env("PG_DATABASE_1", "postgres"),
    ),
    _server(
        "PG-PROD-02",
        _env("PG_HOST_2", "pg-server-02.postgres.database.azure.com"),
        "postgres",
        username=PG_USER,
        password_env="PG_PASSWORD",
        port=5432,
        database=_env("PG_DATABASE_2", "postgres"),
    ),
]

ORACLE_SERVERS = [
    _server(
        "ORA-PROD-01",
        _env("ORACLE_HOST", "oracle-host01.example.local"),
        "oracle",
        username=ORACLE_USER,
        password_env="ORACLE_PASSWORD",
        port=1521,
        service_name=_env("ORACLE_SERVICE_NAME", "ORCLPDB1"),
    ),
]


def _mysql_servers():
    host = _env("MYSQL_HOST")
    if not host:
        return []
    return [
        _server(
            _env("MYSQL_NAME", "MYSQLPROD"),
            host,
            "mysql",
            username=MYSQL_USER,
            password_env="MYSQL_PASSWORD",
            port=int(_env("MYSQL_PORT", "3306") or "3306"),
            database=_env("MYSQL_DATABASE", "mysql"),
            ssl=_env("MYSQL_SSL", ""),
        )
    ]


MYSQL_SERVERS = _mysql_servers()

ALL_SERVERS = SQL_SERVERS + PG_SERVERS + ORACLE_SERVERS + MYSQL_SERVERS


def server_by_key(key):
    key_l = (key or "").lower()
    for server in ALL_SERVERS:
        names = {
            server["name"].lower(),
            server["sqlname"].lower(),
            server["sqlname"].split(".", 1)[0].lower(),
        }
        if key_l in names:
            return server
    return None


def public_view(server):
    return {key: value for key, value in server.items() if key not in SECRET_FIELDS}
