import pytest
from backend import create_app
from backend.extensions import db


@pytest.fixture(scope="session")
def app():
    """Create and configure a new test application instance."""
    # We use your exact key names from Config class to override them
    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "something-supersecret-and-complex-as-an-initial-secret-key",
        "JWT_SECRET_KEY": "like-the-super-secret-key-above-using-a-more-secret-key-for-jwt",

        # --- THE BYPASS ---
        # This prevents the 401/400 errors for missing X-CSRF-TOKEN headers
        "JWT_COOKIE_CSRF_PROTECT": False,
        "JWT_CSRF_CHECK_FORM": False,

        # Ensure cookies work in the test environment (non-HTTPS)
        "JWT_COOKIE_SECURE": False,
        "JWT_COOKIE_SAMESITE": "Lax",
    }

    # The factory will now prioritize 'test_config' over 'config.py'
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
    """Registers and logs in a user. CSRF is bypassed by app config."""
    # Register
    client.post("/auth/register", json={
        "username": "testuser",
        "password": "StrongPass123!"
    })

    # Login - Sets access_token_cookie and refresh_token_cookie
    login_response = client.post("/auth/login", json={
        "username": "testuser",
        "password": "StrongPass123!"
    })

    assert login_response.status_code == 200, f"Login failed: {login_response.data}"

    # Because JWT_COOKIE_CSRF_PROTECT is False, you don't need to
    # manually extract or send X-CSRF-TOKEN headers in your tests.
    return client