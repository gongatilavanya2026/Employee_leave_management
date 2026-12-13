def auth(token):
    return {"Authorization": f"Bearer {token}"}


def payload(**overrides):
    data = {
        "leave_type": "Casual",
        "start_date": "2027-01-10",
        "end_date": "2027-01-12",
        "reason": "Personal work",
    }
    data.update(overrides)
    return data


def create(client, token, data=None):
    return client.post("/api/leaves", headers=auth(token), json=data or payload())
