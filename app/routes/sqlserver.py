from flask import Blueprint

from app.routes.helpers import metric_page
from app.services.sqlserver import (
    get_blocking_sessions,
    get_connection_count,
    get_custom_long_queries,
    get_database_size,
    get_failed_jobs,
    get_long_queries,
    get_running_jobs,
    get_sessions,
    get_sql_logs,
    has_custom_long_queries,
)

sqlserver_bp = Blueprint("sqlserver", __name__, url_prefix="/server/sql")


@sqlserver_bp.route("/<server_name>/sessions")
def sql_sessions(server_name):
    return metric_page(
        server_name,
        "Active Sessions",
        get_sessions,
    )


@sqlserver_bp.route("/<server_name>/long_queries")
def sql_long_queries(server_name):
    return metric_page(
        server_name,
        "Long Running Queries (Greater than 10 Mins)",
        get_long_queries,
    )


@sqlserver_bp.route("/<server_name>/custom_long_queries")
def sql_custom_long_queries(server_name):
    server = {"name": server_name}
    if not has_custom_long_queries(server):
        return "Not available on this server.", 404
    return metric_page(
        server_name,
        "Custom Long Running Queries (Greater than 1 hr)",
        get_custom_long_queries,
    )


@sqlserver_bp.route("/<server_name>/running_jobs")
def sql_running_jobs(server_name):
    return metric_page(
        server_name,
        "Running Jobs",
        get_running_jobs,
    )


@sqlserver_bp.route("/<server_name>/blocking")
def sql_blocking(server_name):
    return metric_page(
        server_name,
        "Blocking Sessions",
        get_blocking_sessions,
    )


@sqlserver_bp.route("/<server_name>/sql_logs")
def sql_logs(server_name):
    return metric_page(
        server_name,
        "SQL Server Error Logs",
        get_sql_logs,
    )


@sqlserver_bp.route("/<server_name>/failed_jobs")
def sql_failed_jobs(server_name):
    return metric_page(
        server_name,
        "Failed Jobs",
        get_failed_jobs,
    )


@sqlserver_bp.route("/<server_name>/database_size")
def sql_database_size(server_name):
    return metric_page(
        server_name,
        "Database Size",
        get_database_size,
    )


@sqlserver_bp.route("/<server_name>/connection_count")
def sql_connection_count(server_name):
    return metric_page(
        server_name,
        "Connection Count",
        get_connection_count,
    )
