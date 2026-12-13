from flask import Flask, jsonify
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_caching import Cache
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException

from .config import Config
from .logging_config import configure_logging

# Extensions are created once and attached to the application in the factory.
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cache = Cache()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    configure_logging(app, "api.log")
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cache.init_app(app)

    from . import models  # noqa: F401 - register SQLAlchemy models
    from .routes.auth import auth_bp
    from .routes.leaves import leaves_bp
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(leaves_bp, url_prefix="/api/leaves")

    @app.get("/")
    @app.get("/health")
    def health():
        return jsonify({"name": "Leave Management API", "status": "ok"}), 200

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return jsonify({"error": error.description}), error.code
        app.logger.exception("unexpected_api_error")
        return jsonify({"error": "An unexpected server error occurred"}), 500

    @jwt.unauthorized_loader
    def missing_token(_reason):
        return jsonify({"error": "Authentication required"}), 401

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return jsonify({"error": "Invalid or expired access token"}), 401

    @jwt.expired_token_loader
    def expired_token(_header, _payload):
        return jsonify({"error": "Invalid or expired access token"}), 401

    app.logger.info("api_application_started", extra={"outcome": "testing" if app.testing else "ready"})
    return app
