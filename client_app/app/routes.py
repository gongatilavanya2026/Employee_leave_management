import requests
from flask import Blueprint, current_app, render_template, request, session, redirect, url_for, jsonify, flash

bp = Blueprint("main", __name__)


def api(path, method="GET", **kwargs):
    headers = kwargs.pop("headers", {})
    token = session.get("api_token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        return requests.request(
            method, current_app.config["API_BASE_URL"].rstrip("/") + path,
            headers=headers, timeout=8, **kwargs
        )
    except requests.RequestException as exc:
        current_app.logger.error("api_connection_failed", extra={"outcome": type(exc).__name__})
        return None


def signed_in():
    return bool(session.get("user") and session.get("api_token"))


def fetch_leaves(status=None):
    params = {"status": status} if status else {}
    response = api("/api/leaves", params=params)
    if response is None:
        return None, "The API is unavailable. Start the backend application first."
    if response.status_code == 401:
        session.clear()
        return None, "Your session has expired. Please sign in again."
    if not response.ok:
        return None, "Unable to load leave requests."
    try:
        return response.json().get("leaves", []), None
    except ValueError:
        return None, "The API returned an invalid response."


@bp.get("/")
def index():
    if not signed_in():
        return redirect(url_for("main.login"))
    return redirect(url_for("main.dashboard"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if signed_in():
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        response = api(
            "/api/auth/login", "POST",
            json={
                "identifier": request.form.get("identifier", ""),
                "password": request.form.get("password", ""),
            },
        )
        if response is None:
            flash("Cannot connect to the API. Start the backend first.", "danger")
        elif response.ok:
            payload = response.json()
            session.clear()
            session["api_token"] = payload["access_token"]
            session["user"] = payload["user"]
            current_app.logger.info("client_login_succeeded", extra={"actor_id": payload["user"].get("id"), "outcome": "success"})
            return redirect(url_for("main.dashboard"))
        else:
            current_app.logger.warning("client_login_failed", extra={"outcome": "denied"})
            try:
                flash(response.json().get("error", "Invalid name/email or password"), "danger")
            except ValueError:
                flash("Unable to sign in. Please try again.", "danger")
    return render_template("login.html")


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if signed_in():
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("signup.html")

        response = api(
            "/api/auth/register", "POST",
            json={
                "full_name": request.form.get("full_name", ""),
                "email": request.form.get("email", ""),
                "password": password,
            },
        )
        if response is None:
            flash("Cannot connect to the API. Start the backend first.", "danger")
        elif response.status_code == 201:
            payload = response.json()
            session.clear()
            session["api_token"] = payload["access_token"]
            session["user"] = payload["user"]
            current_app.logger.info("client_employee_registered", extra={"actor_id": payload["user"].get("id"), "outcome": "success"})
            flash("Your employee account has been created.", "success")
            return redirect(url_for("main.dashboard"))
        else:
            try:
                flash(response.json().get("error", "Unable to create account."), "danger")
            except ValueError:
                flash("Unable to create account. Please try again.", "danger")
    return render_template("signup.html")

@bp.get("/dashboard")
def dashboard():
    if not signed_in():
        return redirect(url_for("main.login"))
    leaves, error = fetch_leaves()
    if error:
        if not signed_in():
            return redirect(url_for("main.login"))
        flash(error, "danger")
        leaves = []
    return render_template("dashboard.html", leaves=leaves, user=session["user"], active_status="")


@bp.get("/admin")
def admin_dashboard():
    if not signed_in():
        return redirect(url_for("main.login"))
    if session["user"].get("role") != "Admin":
        flash("Administrator access is required.", "danger")
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("main.dashboard"))


@bp.get("/leaves")
def leaves_page():
    if not signed_in():
        return redirect(url_for("main.login"))
    status = request.args.get("status", "")
    leaves, error = fetch_leaves(status or None)
    if error:
        if "session has expired" in error.lower():
            return redirect(url_for("main.login"))
        flash(error, "danger")
        leaves = []
    if request.args.get("partial") == "1":
        return render_template("leave_table.html", leaves=leaves, user=session["user"])
    return render_template("leaves.html", leaves=leaves, user=session["user"], active_status=status)


@bp.route("/logout", methods=["GET", "POST"])
def logout():
    actor_id = session.get("user", {}).get("id")
    session.clear()
    current_app.logger.info("client_logout", extra={"actor_id": actor_id, "outcome": "success"})
    flash("You have been signed out.", "success")
    return redirect(url_for("main.login"))


def proxy_response(response):
    if response is None:
        return jsonify(error="The API is unavailable. Start the backend first."), 503
    if response.status_code == 401:
        session.clear()
    try:
        payload = response.json()
    except ValueError:
        payload = {"error": "The API returned an invalid response."}
    if response.status_code == 401:
        payload["login_required"] = True
    return jsonify(payload), response.status_code


@bp.get("/api/leaves")
def ajax_list():
    if not signed_in():
        return jsonify(error="Login required"), 401
    return proxy_response(api("/api/leaves", params=request.args.to_dict()))


@bp.post("/api/leaves")
def ajax_create():
    if not signed_in():
        return jsonify(error="Login required"), 401
    return proxy_response(api("/api/leaves", "POST", json=request.get_json(silent=True) or {}))


@bp.route("/api/leaves/<int:leave_id>", methods=["PATCH", "DELETE"])
def ajax_change(leave_id):
    if not signed_in():
        return jsonify(error="Login required"), 401
    body = request.get_json(silent=True) if request.method == "PATCH" else None
    return proxy_response(api(f"/api/leaves/{leave_id}", request.method, json=body))


@bp.patch("/api/leaves/<int:leave_id>/decision")
def ajax_decision(leave_id):
    if not signed_in():
        return jsonify(error="Login required"), 401
    if session["user"].get("role") != "Admin":
        current_app.logger.warning("client_admin_action_denied", extra={"actor_id": session["user"].get("id"), "outcome": "denied"})
        return jsonify(error="Admin access required"), 403
    return proxy_response(api(
        f"/api/leaves/{leave_id}/decision", "PATCH",
        json=request.get_json(silent=True) or {},
    ))
