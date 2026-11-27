from flask import Blueprint, redirect, render_template, request, session, url_for

from app.users import authenticate, is_allowed_session_user, normalize_user_id

auth_bp = Blueprint("auth", __name__)


def _safe_next(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("dashboard.dashboard")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user") and is_allowed_session_user(session.get("user")):
        return redirect(url_for("dashboard.dashboard"))
    if session.get("user"):
        session.clear()

    next_url = _safe_next(request.values.get("next", ""))
    error = None
    # Never prefill Windows SAM / browser-remembered contractor ids.
    user_id = ""

    if request.method == "POST":
        user_id = (request.form.get("user_id") or "").strip()
        password = request.form.get("password") or ""
        user, error = authenticate(user_id, password)
        if user:
            session["user"] = user["username"]
            session["role"] = user["role"]
            return redirect(next_url)
        # Keep only valid company-domain drafts; clear .ext / Windows attempts.
        user_id = normalize_user_id(user_id) or ""

    return render_template(
        "login.html",
        error=error,
        next_url=next_url,
        user_id=user_id,
    )


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
