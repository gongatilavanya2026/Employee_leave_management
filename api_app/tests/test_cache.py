from tests.test_helpers import auth, create


def test_cached_read_is_invalidated_after_create(client, tokens):
    first = client.get("/api/leaves", headers=auth(tokens["alice"]))
    second = client.get("/api/leaves", headers=auth(tokens["alice"]))
    assert first.json["cache"] == "MISS"
    assert second.json["cache"] == "HIT"
    create(client, tokens["alice"])
    third = client.get("/api/leaves", headers=auth(tokens["alice"]))
    assert third.json["cache"] == "MISS"
    assert len(third.json["leaves"]) == 1


def test_cache_is_scoped_between_employees(client, tokens):
    create(client, tokens["alice"])
    create(client, tokens["bob"])
    alice = client.get("/api/leaves", headers=auth(tokens["alice"]))
    bob = client.get("/api/leaves", headers=auth(tokens["bob"]))
    assert len(alice.json["leaves"]) == 1
    assert len(bob.json["leaves"]) == 1
    assert alice.json["leaves"][0]["employee_id"] != bob.json["leaves"][0]["employee_id"]
