# tests/conftest.py
import pytest
from rad import create_app
from rad.extensions import db

@pytest.fixture(scope="session")
def app():
    """Create and configure a new test application instance."""
    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
        "JWT_SECRET_KEY": "test-jwt-secret-key-for-testing-only",
        "JWT_COOKIE_SECURE": False,           # Must be False for tests
        "JWT_COOKIE_SAMESITE": "Lax",
        "JWT_CSRF_CHECK_FORM": True,
    }
    app = create_app(test_config)

    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def authenticated_client(client):
    """Register a user, login, and return client with valid session cookies."""
    # Register
    client.post("/auth/register", json={
        "username": "testuser",
        "password": "StrongPass123!"
    })

    # Login - this sets the access and refresh cookies
    login_response = client.post("/auth/login", json={
        "username": "testuser",
        "password": "StrongPass123!"
    })

    assert login_response.status_code == 200, "Login failed in fixture"

    return client   # Return the same client (cookies are preserved)