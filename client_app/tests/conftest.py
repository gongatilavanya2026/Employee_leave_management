import pytest
from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "client-test-secret-at-least-32-characters-long",
        "SESSION_CACHE_DIR": str(tmp_path / "sessions"),
        "WTF_CSRF_ENABLED": False,
    })


@pytest.fixture
def client(app):
    return app.test_client()
