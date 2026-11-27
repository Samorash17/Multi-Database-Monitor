import os
from pathlib import Path

from flask import Flask, redirect, request, session, url_for

from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.mysql import mysql_bp
from app.routes.oracle import oracle_bp
from app.routes.postgres import postgres_bp
from app.routes.sqlserver import sqlserver_bp
from app.settings import ALLOWED_DOMAIN, APP_NAME
from app.users import is_allowed_session_user

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app():
    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    # Set FLASK_SECRET_KEY in .env; a random key is used otherwise (sessions reset on restart).
    app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(sqlserver_bp)
    app.register_blueprint(postgres_bp)
    app.register_blueprint(oracle_bp)
    app.register_blueprint(mysql_bp)

    @app.context_processor
    def inject_branding():
        return {"app_name": APP_NAME, "allowed_domain": ALLOWED_DOMAIN}

    @app.before_request
    def require_login():
        if request.endpoint in ("static", "auth.login", "auth.logout"):
            return None
        user = session.get("user")
        if user and is_allowed_session_user(user):
            return None
        # Drop Windows/.ext sessions; force a company-domain login.
        if user:
            session.clear()
        return redirect(url_for("auth.login", next=request.path))

    return app

