from functools import wraps
from flask import jsonify, current_app
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from . import db
from .models import Employee


def current_employee():
    identity = get_jwt_identity()
    try:
        return db.session.get(Employee, int(identity))
    except (TypeError, ValueError):
        return None


def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = current_employee()
            if not user or not user.is_active:
                return jsonify(error="Account is unavailable"), 401
            if user.role not in roles:
                current_app.logger.warning(
                    "role_permission_denied",
                    extra={"actor_id": user.id, "role": user.role, "outcome": "denied"},
                )
                return jsonify(error="You are not authorized to perform this action"), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
