def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"Sign in to LeaveDesk" in response.data


def test_dashboard_redirects_when_logged_out(client):
    assert client.get("/dashboard").status_code == 302


def test_logout_clears_session(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 1, "role": "Employee"}
        session["api_token"] = "test-token"
    client.get("/logout")
    with client.session_transaction() as session:
        assert "user" not in session
        assert "api_token" not in session


def test_ajax_leaves_requires_login(client):
    assert client.get("/api/leaves").status_code == 401


def test_decision_route_blocks_employee(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 1, "role": "Employee"}
        session["api_token"] = "fake-token"
    response = client.patch("/api/leaves/1/decision", json={"status": "Approved"})
    assert response.status_code == 403


def test_admin_route_redirects_employee(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 1, "role": "Employee"}
        session["api_token"] = "fake-token"
    response = client.get("/admin")
    assert response.status_code == 302


def test_leave_history_requires_login(client):
    assert client.get("/leaves").status_code == 302


def test_signup_page_loads(client):
    response = client.get("/signup")
    assert response.status_code == 200
    assert b"Create your account" in response.data


def test_login_page_accepts_name_or_email_label(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"Full name or email" in response.data


def test_signup_rejects_password_mismatch_without_calling_api(client, monkeypatch):
    def unexpected_api_call(*args, **kwargs):
        raise AssertionError("API should not be called when passwords do not match")

    monkeypatch.setattr("app.routes.api", unexpected_api_call)
    response = client.post("/signup", data={
        "full_name": "New Employee",
        "email": "new.employee@example.com",
        "password": "Password123!",
        "confirm_password": "Different123!",
    })
    assert response.status_code == 200
    assert b"Passwords do not match" in response.data


def test_signup_starts_session_after_successful_registration(client, monkeypatch):
    class FakeResponse:
        status_code = 201
        ok = True

        @staticmethod
        def json():
            return {
                "access_token": "test-registration-token",
                "user": {"id": 42, "full_name": "New Employee", "email": "new.employee@example.com", "role": "Employee"},
            }

    def fake_api(path, method="GET", **kwargs):
        assert path == "/api/auth/register"
        assert method == "POST"
        assert kwargs["json"]["full_name"] == "New Employee"
        return FakeResponse()

    monkeypatch.setattr("app.routes.api", fake_api)
    response = client.post("/signup", data={
        "full_name": "New Employee",
        "email": "new.employee@example.com",
        "password": "Password123!",
        "confirm_password": "Password123!",
    })
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session["user"]["role"] == "Employee"
        assert session["api_token"] == "test-registration-token"


def test_authenticated_ajax_list_proxies_api_response(client, monkeypatch):
    class FakeResponse:
        status_code = 200
        ok = True

        @staticmethod
        def json():
            return {"leaves": [{"id": 7, "status": "Pending"}], "cache": "HIT"}

    def fake_api(path, method="GET", **kwargs):
        assert path == "/api/leaves"
        assert method == "GET"
        return FakeResponse()

    monkeypatch.setattr("app.routes.api", fake_api)
    with client.session_transaction() as session:
        session["user"] = {"id": 1, "role": "Employee"}
        session["api_token"] = "server-side-test-token"

    response = client.get("/api/leaves")
    assert response.status_code == 200
    assert response.json["leaves"][0]["id"] == 7
    assert response.json["cache"] == "HIT"
