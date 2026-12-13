from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from sqlalchemy import func, or_
from ..models import Employee
from .. import db

auth_bp = Blueprint("auth", __name__)


def _issue_login_response(user):
    token = create_access_token(
        identity=str(user.id), additional_claims={"role": user.role}
    )
    current_app.logger.info(
        "login_succeeded",
        extra={"actor_id": user.id, "role": user.role, "outcome": "success"},
    )
    return jsonify(access_token=token, user=user.to_dict()), 200


@auth_bp.post("/register")
def register_employee():
    """Public employee self-registration. Public registration can never create an Admin."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Request body must be a JSON object"), 400

    full_name = data.get("full_name") or data.get("name") or ""
    email = data.get("email") or ""
    password = data.get("password") or ""

    if not isinstance(full_name, str) or not isinstance(email, str) or not isinstance(password, str):
        return jsonify(error="Name, email and password must be text"), 400

    full_name = " ".join(full_name.split())
    email = email.strip().lower()

    if not full_name or not email or not password:
        return jsonify(error="Full name, email and password are required"), 400
    if len(full_name) < 2 or len(full_name) > 120:
        return jsonify(error="Full name must contain 2 to 120 characters"), 400
    if len(email) > 254 or "@" not in email or email.startswith("@") or email.endswith("@"):
        return jsonify(error="Enter a valid email address"), 400
    if len(password) < 8:
        return jsonify(error="Password must contain at least 8 characters"), 400
    if len(password) > 128:
        return jsonify(error="Password must contain 128 characters or fewer"), 400

    existing_email = Employee.query.filter(func.lower(Employee.email) == email).first()
    if existing_email:
        return jsonify(error="An account with this email already exists. Please sign in."), 409

    # Names are used as a login identifier, so newly registered names must be unique.
    existing_name = Employee.query.filter(
        func.lower(Employee.full_name) == full_name.casefold()
    ).first()
    if existing_name:
        return jsonify(error="This name is already registered. Please sign in using your name or use a different full name."), 409

    employee = Employee(
        full_name=full_name,
        email=email,
        role="Employee",  # Never accept a role supplied by the public client.
        is_active=True,
    )
    employee.set_password(password)
    db.session.add(employee)
    db.session.commit()

    current_app.logger.info(
        "employee_registered",
        extra={"actor_id": employee.id, "role": employee.role, "outcome": "success"},
    )
    token = create_access_token(
        identity=str(employee.id), additional_claims={"role": employee.role}
    )
    return jsonify(
        message="Employee account created successfully",
        access_token=token,
        user=employee.to_dict(),
    ), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Request body must be a JSON object"), 400

    identifier = data.get("identifier") or data.get("name") or data.get("email") or ""
    password = data.get("password") or ""
    if not isinstance(identifier, str) or not isinstance(password, str):
        return jsonify(error="Name/email and password are required"), 400
    identifier = " ".join(identifier.split())
    if not identifier or not password:
        return jsonify(error="Name/email and password are required"), 400

    # Support login by full name (requested employee workflow) and email
    # (backwards compatibility and convenient Admin login).
    candidates = Employee.query.filter(
        Employee.is_active.is_(True),
        or_(
            func.lower(Employee.email) == identifier.lower(),
            func.lower(Employee.full_name) == identifier.casefold(),
        ),
    ).limit(2).all()
    user = candidates[0] if len(candidates) == 1 else None

    if not user or not user.check_password(password):
        current_app.logger.warning("login_failed", extra={"outcome": "denied"})
        return jsonify(error="Invalid name/email or password"), 401

    return _issue_login_response(user)


@auth_bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(Employee, int(get_jwt_identity()))
    if not user or not user.is_active:
        return jsonify(error="Account is unavailable"), 401
    return jsonify(user=user.to_dict()), 200
