import pytest
from app import create_app, db, cache
from app.models import Employee


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "JWT_SECRET_KEY": "test-only-jwt-secret-at-least-32-characters-long",
        "WTF_CSRF_ENABLED": False,
    })
    with application.app_context():
        cache.clear()
        db.create_all()
        users = [
            ("Admin", "admin@test.com", "AdminPass123!", "Admin"),
            ("Alice", "alice@test.com", "AlicePass123!", "Employee"),
            ("Bob", "bob@test.com", "BobPass123!", "Employee"),
        ]
        for name, email, password, role in users:
            user = Employee(full_name=name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
        db.session.commit()
        yield application
        db.session.remove()
        db.drop_all()
        cache.clear()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def tokens(client):
    def login(email, password):
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        return response.get_json()["access_token"]
    return {
        "admin": login("admin@test.com", "AdminPass123!"),
        "alice": login("alice@test.com", "AlicePass123!"),
        "bob": login("bob@test.com", "BobPass123!"),
    }
