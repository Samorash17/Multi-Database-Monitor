from flask import Blueprint

from app.routes.helpers import metric_page
from app.services.oracle import (
    get_oracle_blocking,
    get_oracle_connection_count,
    get_oracle_database_size,
    get_oracle_errors,
    get_oracle_failed_jobs,
    get_oracle_long_queries,
    get_oracle_running_jobs,
    get_oracle_sessions,
)

oracle_bp = Blueprint("oracle", __name__, url_prefix="/server/oracle")

NOT_FOUND = "Oracle Server Not Found"


@oracle_bp.route("/<server_name>/sessions")
def oracle_sessions(server_name):
    return metric_page(server_name, "Oracle Active Sessions", get_oracle_sessions, NOT_FOUND)


@oracle_bp.route("/<server_name>/long_queries")
def oracle_long_queries(server_name):
    return metric_page(server_name, "Oracle Long Running Queries (Greater than 10 Mins)", get_oracle_long_queries, NOT_FOUND)


@oracle_bp.route("/<server_name>/blocking")
def oracle_blocking(server_name):
    return metric_page(server_name, "Oracle Blocking Sessions", get_oracle_blocking, NOT_FOUND)


@oracle_bp.route("/<server_name>/failed_jobs")
def oracle_failed_jobs(server_name):
    return metric_page(server_name, "Oracle Failed Jobs", get_oracle_failed_jobs, NOT_FOUND)


@oracle_bp.route("/<server_name>/running_jobs")
def oracle_running_jobs(server_name):
    return metric_page(server_name, "Oracle Running Jobs", get_oracle_running_jobs, NOT_FOUND)


@oracle_bp.route("/<server_name>/ora_errors")
def oracle_errors(server_name):
    return metric_page(server_name, "Ora Errors", get_oracle_errors, NOT_FOUND)


@oracle_bp.route("/<server_name>/database_size")
def oracle_database_size(server_name):
    return metric_page(server_name, "Oracle Database Size", get_oracle_database_size, NOT_FOUND)


@oracle_bp.route("/<server_name>/connection_count")
def oracle_connection_count(server_name):
    return metric_page(server_name, "Oracle Connection Count", get_oracle_connection_count, NOT_FOUND)
