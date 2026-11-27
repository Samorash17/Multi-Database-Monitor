from concurrent.futures import ThreadPoolExecutor

from flask import Blueprint, jsonify, render_template, request

from app.routes.helpers import find_server
from app.services import status_cache
from app.services.host import get_server_metrics, pending_metrics
from app.services.mysql import (
    get_mysql_blocking,
    get_mysql_connection_count,
    get_mysql_database_size,
    get_mysql_errors,
    get_mysql_long_queries,
    get_mysql_server_info,
    get_mysql_sessions,
)
from app.services.oracle import (
    get_oracle_blocking,
    get_oracle_connection_count,
    get_oracle_database_size,
    get_oracle_errors,
    get_oracle_failed_jobs,
    get_oracle_long_queries,
    get_oracle_running_jobs,
    get_oracle_server_info,
    get_oracle_sessions,
)
from app.services.postgres import (
    get_pg_autovacuum,
    get_pg_bloat,
    get_pg_connection_count,
    get_pg_db_size,
    get_pg_long_queries,
    get_pg_server_info,
    get_pg_sessions,
)
from app.services.sqlserver import (
    get_blocking_sessions,
    get_connection_count,
    get_custom_long_queries,
    get_failed_jobs,
    get_long_queries,
    get_running_jobs,
    get_sessions,
    get_sql_server_info,
    has_custom_long_queries,
)
from app.settings import ALL_SERVERS, public_view

dashboard_bp = Blueprint("dashboard", __name__)


def _run_parallel(jobs):
    if not jobs:
        return {}
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures = {
            name: pool.submit(func, *args)
            for name, func, args in jobs
        }
        return {name: future.result() for name, future in futures.items()}


def _server_info(server, *, fast=False):
    if server["type"] == "postgres":
        return get_pg_server_info(server, fast=fast)
    if server["type"] == "oracle":
        return get_oracle_server_info(server, fast=fast)
    if server["type"] == "mysql":
        return get_mysql_server_info(server, fast=fast)
    return get_sql_server_info(server, fast=fast)


def _status_payload(server, info, cached=False):
    return {
        "name": server["name"],
        "status": info["status"],
        "edition": info["edition"],
        "version": info["version"],
        "error": info.get("error") or "",
        "cached": cached,
    }


def _check_server_status(server, *, refresh=False):
    if not refresh:
        cached = status_cache.get(server["name"])
        if cached is not None:
            return _status_payload(server, cached, cached=True)

    info = _server_info(server, fast=True)
    payload = {
        "status": info["status"],
        "edition": info["edition"],
        "version": info["version"],
        "error": info.get("error") or "",
    }
    status_cache.set(server["name"], payload)
    return _status_payload(server, payload, cached=False)


def _dashboard_servers():
    servers = []
    for server in ALL_SERVERS:
        item = public_view(server)
        cached = status_cache.get(server["name"])
        if cached:
            item["status"] = cached["status"]
            item["edition"] = cached["edition"]
            item["version"] = cached["version"]
            item["error"] = cached.get("error") or ""
        else:
            item["status"] = "CHECKING"
            item["edition"] = "…"
            item["version"] = "…"
        servers.append(item)
    return servers


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", servers=_dashboard_servers())


@dashboard_bp.route("/api/dashboard/status")
def dashboard_status():
    refresh = request.args.get("refresh") == "1"
    name = (request.args.get("name") or "").strip()

    if name:
        server = next((s for s in ALL_SERVERS if s["name"] == name), None)
        if server is None:
            return jsonify({"error": f"Unknown server '{name}'"}), 404
        return jsonify(_check_server_status(server, refresh=refresh))

    def check(server):
        return _check_server_status(server, refresh=refresh)

    workers = min(16, max(len(ALL_SERVERS), 1))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return jsonify(list(pool.map(check, ALL_SERVERS)))



@dashboard_bp.route("/server/<server_name>")
def server_detail(server_name):
    server = find_server(server_name, match_sqlname=True)
    if server is None:
        return f"Server '{server_name}' not found.", 404

    if request.args.get("live") != "1":
        shown = public_view(server)
        shown["status"] = "CHECKING"
        shown["edition"] = "…"
        shown["version"] = "…"
        return render_template(
            "server_menu.html",
            server=shown,
            server_name=server_name,
            metrics=pending_metrics(),
            loading=True,
        )

    context = {
        "server": server,
        "server_name": server_name,
    }

    server = dict(server)
    if server["type"] == "postgres":
        jobs = [
            ("server_info", get_pg_server_info, (server,)),
            ("pg_sessions", get_pg_sessions, (server,)),
            ("pg_bloat", get_pg_bloat, (server,)),
            ("pg_autovacuum", get_pg_autovacuum, (server,)),
            ("pg_long_queries", get_pg_long_queries, (server,)),
            ("pg_db_sizes", get_pg_db_size, (server,)),
            ("pg_connection_count", get_pg_connection_count, (server,)),
        ]
    elif server["type"] == "oracle":
        jobs = [
            ("server_info", get_oracle_server_info, (server,)),
            ("oracle_sessions", get_oracle_sessions, (server,)),
            ("oracle_long_queries", get_oracle_long_queries, (server,)),
            ("oracle_blocking", get_oracle_blocking, (server,)),
            ("oracle_failed_jobs", get_oracle_failed_jobs, (server,)),
            ("oracle_running_jobs", get_oracle_running_jobs, (server,)),
            ("oracle_errors", get_oracle_errors, (server,)),
            ("oracle_database_size", get_oracle_database_size, (server,)),
            ("oracle_connection_count", get_oracle_connection_count, (server,)),
        ]
    elif server["type"] == "mysql":
        jobs = [
            ("server_info", get_mysql_server_info, (server,)),
            ("mysql_sessions", get_mysql_sessions, (server,)),
            ("mysql_long_queries", get_mysql_long_queries, (server,)),
            ("mysql_blocking", get_mysql_blocking, (server,)),
            ("mysql_database_size", get_mysql_database_size, (server,)),
            ("mysql_connection_count", get_mysql_connection_count, (server,)),
            ("mysql_errors", get_mysql_errors, (server,)),
        ]
    else:
        jobs = [
            ("server_info", get_sql_server_info, (server,)),
            ("sessions", get_sessions, (server,)),
            ("long_queries", get_long_queries, (server,)),
            ("blocking", get_blocking_sessions, (server,)),
            ("failed_jobs", get_failed_jobs, (server,)),
            ("rows", get_running_jobs, (server,)),
            ("sql_connection_count", get_connection_count, (server,)),
        ]
        if has_custom_long_queries(server):
            jobs.append(
                ("custom_long_queries", get_custom_long_queries, (server,))
            )
    jobs.append(("metrics", get_server_metrics, (server,)))
    context.update(_run_parallel(jobs))
    info = context.pop("server_info", None)
    if info:
        server["status"] = info["status"]
        server["edition"] = info["edition"]
        server["version"] = info["version"]
        if info.get("error"):
            server["error"] = info["error"]
    if server.get("status") == "OFFLINE":
        context["metrics"]["offline"] = True
        context["metrics"]["pending"] = False
    context["server"] = public_view(server)

    return render_template("server_menu.html", **context)
