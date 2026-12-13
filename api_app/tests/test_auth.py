from tests.test_helpers import auth


def test_valid_login(client):
    response = client.post("/api/auth/login", json={"email": "alice@test.com", "password": "AlicePass123!"})
    assert response.status_code == 200
    assert response.json["user"]["role"] == "Employee"
    assert response.json["access_token"]


def test_invalid_login_rejected(client):
    response = client.post("/api/auth/login", json={"email": "alice@test.com", "password": "wrong"})
    assert response.status_code == 401


def test_login_missing_fields(client):
    assert client.post("/api/auth/login", json={"email": ""}).status_code == 400


def test_me_returns_current_user(client, tokens):
    response = client.get("/api/auth/me", headers=auth(tokens["alice"]))
    assert response.status_code == 200
    assert response.json["user"]["email"] == "alice@test.com"


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_invalid_token_is_rejected(client):
    response = client.get("/api/auth/me", headers=auth("not-a-real-token"))
    assert response.status_code == 401


def test_employee_can_login_using_full_name(client):
    response = client.post("/api/auth/login", json={"identifier": "Alice", "password": "AlicePass123!"})
    assert response.status_code == 200
    assert response.json["user"]["full_name"] == "Alice"


def test_employee_can_register_and_is_assigned_employee_role(client):
    response = client.post("/api/auth/register", json={
        "full_name": "New Employee",
        "email": "new.employee@test.com",
        "password": "NewEmployee123!",
        "role": "Admin",
    })
    assert response.status_code == 201
    assert response.json["user"]["role"] == "Employee"
    assert response.json["access_token"]
    assert response.json["user"]["full_name"] == "New Employee"

    login_response = client.post("/api/auth/login", json={
        "identifier": "New Employee",
        "password": "NewEmployee123!",
    })
    assert login_response.status_code == 200
    assert login_response.json["user"]["role"] == "Employee"


def test_registration_rejects_duplicate_email(client):
    response = client.post("/api/auth/register", json={
        "full_name": "Another Alice",
        "email": "alice@test.com",
        "password": "AnotherPass123!",
    })
    assert response.status_code == 409


def test_registration_rejects_duplicate_name(client):
    response = client.post("/api/auth/register", json={
        "full_name": "alice",
        "email": "alice2@test.com",
        "password": "AnotherPass123!",
    })
    assert response.status_code == 409


def test_registration_rejects_short_password(client):
    response = client.post("/api/auth/register", json={
        "full_name": "New Employee",
        "email": "new.employee@test.com",
        "password": "short",
    })
    assert response.status_code == 400
