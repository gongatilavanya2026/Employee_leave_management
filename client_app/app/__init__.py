import os
from flask import Flask
from cachelib import FileSystemCache
from flask_session import Session
from flask_wtf.csrf import CSRFProtect

from .logging_config import configure_logging

csrf = CSRFProtect()
server_session = Session()


def create_app(test_config=None):
    app = Flask(__name__)
    session_dir = (test_config or {}).get("SESSION_CACHE_DIR") or os.getenv("CLIENT_SESSION_DIR", os.path.join(app.instance_path, "sessions"))
    os.makedirs(session_dir, exist_ok=True)
    app.config.update(
        SECRET_KEY=os.getenv("CLIENT_SECRET_KEY", "local-client-session-secret-change-before-deployment"),
        API_BASE_URL=os.getenv("API_BASE_URL", "http://127.0.0.1:5000"),
        SESSION_TYPE="cachelib",
        SESSION_CACHELIB=FileSystemCache(session_dir, threshold=500, mode=0o600),
        SESSION_PERMANENT=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("CLIENT_COOKIE_SECURE", "0") == "1",
        WTF_CSRF_TIME_LIMIT=3600,
        WTF_CSRF_CHECK_DEFAULT=True,
    )
    if test_config:
        app.config.update(test_config)
    if app.config.get("TESTING"):
        app.config.setdefault("WTF_CSRF_ENABLED", False)
    configure_logging(app)
    server_session.init_app(app)
    csrf.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)
    app.logger.info("client_application_started")
    return app
