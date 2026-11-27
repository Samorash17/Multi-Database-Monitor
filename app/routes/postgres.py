from flask import Blueprint

from app.routes.helpers import metric_page
from app.services.postgres import (
    get_pg_autovacuum,
    get_pg_blocking,
    get_pg_bloat,
    get_pg_connection_count,
    get_pg_db_size,
    get_pg_long_queries,
    get_pg_sessions,
)

postgres_bp = Blueprint("postgres", __name__, url_prefix="/server/postgres")


@postgres_bp.route("/<server_name>/sessions")
def pg_sessions(server_name):
    return metric_page(
        server_name,
        "PostgreSQL Active Sessions",
        get_pg_sessions,
    )


@postgres_bp.route("/<server_name>/blocking")
def pg_blocking(server_name):
    return metric_page(
        server_name,
        "PostgreSQL Blocking Sessions",
        get_pg_blocking,
    )


@postgres_bp.route("/<server_name>/long_queries")
def pg_long_queries(server_name):
    return metric_page(
        server_name,
        "PostgreSQL Long Running Queries (Greater than 10 Mins)",
        get_pg_long_queries,
        missing="PostgreSQL Server Not Found",
    )


@postgres_bp.route("/<server_name>/bloat")
def pg_bloat(server_name):
    return metric_page(
        server_name,
        "PostgreSQL Bloat Percentage",
        get_pg_bloat,
    )


@postgres_bp.route("/<server_name>/autovacuum")
def pg_autovacuum(server_name):
    return metric_page(
        server_name,
        "PostgreSQL Autovacuum",
        get_pg_autovacuum,
    )


@postgres_bp.route("/<server_name>/database_size")
def pg_database_size(server_name):
    return metric_page(
        server_name,
        "PostgreSQL Database Size",
        get_pg_db_size,
    )


@postgres_bp.route("/<server_name>/connection_count")
def pg_connection_count(server_name):
    return metric_page(
        server_name,
        "PostgreSQL Connection Count",
        get_pg_connection_count,
    )
