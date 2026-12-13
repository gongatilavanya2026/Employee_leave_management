from datetime import date
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import get_jwt_identity
from .. import db, cache
from ..models import LeaveRequest, Employee
from ..utils import roles_required

leaves_bp = Blueprint("leaves", __name__)
ALLOWED_TYPES = {"Casual", "Sick", "Earned", "Unpaid"}
ALLOWED_STATUSES = {"Pending", "Approved", "Rejected"}


def parse_payload(data, partial=False):
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"
    required = ("leave_type", "start_date", "end_date", "reason")
    if not partial and any(not data.get(key) for key in required):
        return None, "All fields are required"
    values = {}
    if "leave_type" in data:
        leave_type = str(data["leave_type"]).strip()
        if leave_type not in ALLOWED_TYPES:
            return None, "Invalid leave type"
        values["leave_type"] = leave_type
    for key in ("start_date", "end_date"):
        if key in data:
            try:
                values[key] = date.fromisoformat(data[key])
            except (ValueError, TypeError):
                return None, f"Invalid {key}; use YYYY-MM-DD"
    if "reason" in data:
        if not isinstance(data["reason"], str):
            return None, "Reason must be text"
        reason = data["reason"].strip()
        if not reason:
            return None, "Reason is required"
        if len(reason) > 2000:
            return None, "Reason must be 2000 characters or fewer"
        values["reason"] = reason
    if "start_date" in values and "end_date" in values:
        if values["end_date"] < values["start_date"]:
            return None, "End date must be on or after start date"
    return values, None


def invalidate_leave_cache():
    # The cache is small and in-process for this assignment; clearing it ensures
    # every employee/admin scoped result is refreshed after a mutation.
    cache.clear()


@leaves_bp.get("")
@roles_required("Admin", "Employee")
def list_leaves():
    identity = int(get_jwt_identity())
    user = db.session.get(Employee, identity)
    status = request.args.get("status")
    if status and status not in ALLOWED_STATUSES:
        return jsonify(error="Invalid status filter"), 400

    query = LeaveRequest.query if user.role == "Admin" else LeaveRequest.query.filter_by(employee_id=identity)
    if status:
        query = query.filter_by(status=status)
    cache_key = f"leave-list:{user.role}:{user.id}:{status or 'all'}"
    cached = cache.get(cache_key)
    if cached is not None:
        current_app.logger.info("leave_list_cache_hit", extra={"actor_id": user.id, "role": user.role})
        return jsonify(leaves=cached, cache="HIT"), 200

    rows = query.order_by(LeaveRequest.created_at.desc()).all()
    result = [row.to_dict() for row in rows]
    cache.set(cache_key, result, timeout=30)
    current_app.logger.info("leave_list_cache_miss", extra={"actor_id": user.id, "role": user.role})
    return jsonify(leaves=result, cache="MISS"), 200


@leaves_bp.post("")
@roles_required("Employee")
def create_leave():
    data = request.get_json(silent=True) or {}
    if "status" in data or "admin_comment" in data:
        return jsonify(error="Employees cannot set status or administrator comments"), 400
    values, error = parse_payload(data)
    if error:
        return jsonify(error=error), 400
    row = LeaveRequest(employee_id=int(get_jwt_identity()), **values)
    db.session.add(row)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("leave_request_created", extra={"request_id": row.id, "actor_id": row.employee_id})
    return jsonify(message="Leave request created", leave=row.to_dict()), 201


@leaves_bp.get("/<int:leave_id>")
@roles_required("Admin", "Employee")
def get_leave(leave_id):
    row = db.session.get(LeaveRequest, leave_id)
    if not row:
        return jsonify(error="Leave request not found"), 404
    user = db.session.get(Employee, int(get_jwt_identity()))
    if user.role != "Admin" and row.employee_id != user.id:
        current_app.logger.warning("leave_ownership_denied", extra={"actor_id": user.id, "leave_id": leave_id, "outcome": "denied"})
        return jsonify(error="Access denied"), 403
    return jsonify(leave=row.to_dict()), 200


@leaves_bp.route("/<int:leave_id>", methods=["PUT", "PATCH"])
@roles_required("Employee")
def update_leave(leave_id):
    row = db.session.get(LeaveRequest, leave_id)
    if not row:
        return jsonify(error="Leave request not found"), 404
    actor_id = int(get_jwt_identity())
    if row.employee_id != actor_id:
        return jsonify(error="Access denied"), 403
    if row.status != "Pending":
        return jsonify(error="Only Pending requests can be edited"), 400
    data = request.get_json(silent=True) or {}
    if "status" in data or "admin_comment" in data:
        return jsonify(error="Employees cannot change status or admin comment"), 400
    values, error = parse_payload(data, partial=True)
    if error:
        return jsonify(error=error), 400
    new_start = values.get("start_date", row.start_date)
    new_end = values.get("end_date", row.end_date)
    if new_end < new_start:
        return jsonify(error="End date must be on or after start date"), 400
    for key, value in values.items():
        setattr(row, key, value)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("leave_request_updated", extra={"request_id": row.id, "actor_id": actor_id})
    return jsonify(message="Leave request updated", leave=row.to_dict()), 200


@leaves_bp.delete("/<int:leave_id>")
@roles_required("Employee")
def delete_leave(leave_id):
    row = db.session.get(LeaveRequest, leave_id)
    if not row:
        return jsonify(error="Leave request not found"), 404
    actor_id = int(get_jwt_identity())
    if row.employee_id != actor_id:
        return jsonify(error="Access denied"), 403
    if row.status != "Pending":
        return jsonify(error="Only Pending requests can be cancelled"), 400
    request_id = row.id
    db.session.delete(row)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("leave_request_cancelled", extra={"request_id": request_id, "actor_id": actor_id})
    return jsonify(message="Leave request cancelled"), 200


@leaves_bp.patch("/<int:leave_id>/decision")
@roles_required("Admin")
def decide_leave(leave_id):
    row = db.session.get(LeaveRequest, leave_id)
    if not row:
        return jsonify(error="Leave request not found"), 404
    if row.status != "Pending":
        return jsonify(error="Only Pending requests can be decided"), 400
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify(error="Request body must be a JSON object"), 400
    status = data.get("status")
    if not isinstance(status, str) or status not in {"Approved", "Rejected"}:
        return jsonify(error="Status must be Approved or Rejected"), 400
    raw_comment = data.get("admin_comment") or ""
    if not isinstance(raw_comment, str):
        return jsonify(error="Administrator comment must be text"), 400
    comment = raw_comment.strip()
    if len(comment) > 2000:
        return jsonify(error="Administrator comment must be 2000 characters or fewer"), 400
    row.status = status
    row.admin_comment = comment or None
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info(
        "leave_request_decided", extra={"request_id": row.id, "actor_id": int(get_jwt_identity()), "outcome": status.lower()}
    )
    return jsonify(message=f"Request {status.lower()}", leave=row.to_dict()), 200
