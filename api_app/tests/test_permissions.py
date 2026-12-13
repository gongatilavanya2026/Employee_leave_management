from tests.test_helpers import auth, create


def test_employee_list_is_scoped_to_owner(client, tokens):
    create(client, tokens["alice"])
    create(client, tokens["bob"])
    response = client.get("/api/leaves", headers=auth(tokens["alice"]))
    assert response.status_code == 200
    assert len(response.json["leaves"]) == 1
    assert response.json["leaves"][0]["employee_id"] == 2


def test_employee_cannot_read_another_request(client, tokens):
    row = create(client, tokens["bob"]).json["leave"]
    response = client.get(f"/api/leaves/{row['id']}", headers=auth(tokens["alice"]))
    assert response.status_code == 403


def test_employee_cannot_approve(client, tokens):
    row = create(client, tokens["alice"]).json["leave"]
    response = client.patch(f"/api/leaves/{row['id']}/decision", headers=auth(tokens["alice"]), json={"status": "Approved"})
    assert response.status_code == 403
    assert client.get(f"/api/leaves/{row['id']}", headers=auth(tokens["alice"])).json["leave"]["status"] == "Pending"


def test_admin_can_view_all_requests(client, tokens):
    create(client, tokens["alice"])
    create(client, tokens["bob"])
    response = client.get("/api/leaves", headers=auth(tokens["admin"]))
    assert response.status_code == 200
    assert len(response.json["leaves"]) == 2


def test_admin_can_approve_pending_request(client, tokens):
    row = create(client, tokens["alice"]).json["leave"]
    response = client.patch(f"/api/leaves/{row['id']}/decision", headers=auth(tokens["admin"]), json={"status": "Approved", "admin_comment": "Enjoy your leave"})
    assert response.status_code == 200
    assert response.json["leave"]["status"] == "Approved"


def test_employee_cannot_change_status(client, tokens):
    row = create(client, tokens["alice"]).json["leave"]
    response = client.patch(f"/api/leaves/{row['id']}", headers=auth(tokens["alice"]), json={"status": "Approved"})
    assert response.status_code == 400


def test_admin_cannot_decide_already_decided_request(client, tokens):
    row = create(client, tokens["alice"]).json["leave"]
    client.patch(f"/api/leaves/{row['id']}/decision", headers=auth(tokens["admin"]), json={"status": "Approved"})
    response = client.patch(f"/api/leaves/{row['id']}/decision", headers=auth(tokens["admin"]), json={"status": "Rejected"})
    assert response.status_code == 400
