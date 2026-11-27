from flask import Blueprint

from app.routes.helpers import metric_page
from app.services.mysql import (
    get_mysql_blocking,
    get_mysql_connection_count,
    get_mysql_database_size,
    get_mysql_errors,
    get_mysql_long_queries,
    get_mysql_sessions,
)

mysql_bp = Blueprint("mysql", __name__, url_prefix="/server/mysql")

NOT_FOUND = "MySQL Server Not Found"


@mysql_bp.route("/<server_name>/sessions")
def mysql_sessions(server_name):
    return metric_page(server_name, "MySQL Active Sessions", get_mysql_sessions, NOT_FOUND)


@mysql_bp.route("/<server_name>/long_queries")
def mysql_long_queries(server_name):
    return metric_page(
        server_name,
        "MySQL Long Running Queries (Greater than 10 Mins)",
        get_mysql_long_queries,
        NOT_FOUND,
    )


@mysql_bp.route("/<server_name>/blocking")
def mysql_blocking(server_name):
    return metric_page(server_name, "MySQL Blocking Sessions", get_mysql_blocking, NOT_FOUND)


@mysql_bp.route("/<server_name>/database_size")
def mysql_database_size(server_name):
    return metric_page(server_name, "MySQL Database Size", get_mysql_database_size, NOT_FOUND)


@mysql_bp.route("/<server_name>/connection_count")
def mysql_connection_count(server_name):
    return metric_page(server_name, "MySQL Connection Count", get_mysql_connection_count, NOT_FOUND)


@mysql_bp.route("/<server_name>/errors")
def mysql_errors(server_name):
    return metric_page(server_name, "MySQL Error Log", get_mysql_errors, NOT_FOUND)
