from tests.test_helpers import auth, create, payload


def test_employee_can_create_leave(client, tokens):
    response = create(client, tokens["alice"])
    assert response.status_code == 201
    assert response.json["leave"]["status"] == "Pending"


def test_invalid_date_range_rejected(client, tokens):
    response = create(client, tokens["alice"], payload(start_date="2027-01-12", end_date="2027-01-10"))
    assert response.status_code == 400


def test_missing_required_field_rejected(client, tokens):
    response = create(client, tokens["alice"], {"leave_type": "Casual"})
    assert response.status_code == 400


def test_employee_can_update_own_pending_request(client, tokens):
    row = create(client, tokens["alice"]).json["leave"]
    response = client.patch(f"/api/leaves/{row['id']}", headers=auth(tokens["alice"]), json={"reason": "Updated reason"})
    assert response.status_code == 200
    assert response.json["leave"]["reason"] == "Updated reason"


def test_employee_can_cancel_pending_request(client, tokens):
    row = create(client, tokens["alice"]).json["leave"]
    response = client.delete(f"/api/leaves/{row['id']}", headers=auth(tokens["alice"]))
    assert response.status_code == 200


def test_decided_request_cannot_be_changed(client, tokens):
    row = create(client, tokens["alice"]).json["leave"]
    client.patch(f"/api/leaves/{row['id']}/decision", headers=auth(tokens["admin"]), json={"status": "Rejected"})
    response = client.patch(f"/api/leaves/{row['id']}", headers=auth(tokens["alice"]), json={"reason": "change"})
    assert response.status_code == 400


def test_invalid_status_filter_is_rejected(client, tokens):
    response = client.get("/api/leaves?status=Cancelled", headers=auth(tokens["alice"]))
    assert response.status_code == 400


def test_employee_cannot_create_admin_comment(client, tokens):
    response = create(client, tokens["alice"], payload(admin_comment="not allowed"))
    assert response.status_code == 400
