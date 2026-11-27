from flask import render_template, request

from app.services.errors import explain_error
from app.settings import ALL_SERVERS, public_view


def find_server(server_name, match_sqlname=False):
    return next(
        (
            s for s in ALL_SERVERS
            if s["name"] == server_name
            or (match_sqlname and s["sqlname"] == server_name)
        ),
        None,
    )


def metric_page(server_name, title, load_rows, missing="Server Not Found"):
    server = find_server(server_name)
    if server is None:
        return missing, 404

    loading = request.args.get("live") != "1"
    rows = None
    if not loading:
        try:
            rows = load_rows(server)
        except Exception as exc:
            rows = [{"Error": explain_error(exc)}]

    return render_template(
        "metric_table.html",
        title=title,
        server=public_view(server),
        rows=rows,
        loading=loading,
    )
