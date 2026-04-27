# tests/test_auth.py
def test_register(client):
    response = client.post("/auth/register", json={
        "username": "newuser123",
        "password": "StrongPass123!"
    })
    assert response.status_code == 201


def test_login(client):
    client.post("/auth/register", json={
        "username": "testuser",
        "password": "StrongPass123!"
    })
    response = client.post("/auth/login", json={
        "username": "testuser",
        "password": "StrongPass123!"
    })
    assert response.status_code == 200


def test_logout(authenticated_client):
    response = authenticated_client.post("/auth/logout")
    assert response.status_code == 200, f"Logout failed: {response.get_data(as_text=True)}"
    assert "Logged out successfully" in response.get_data(as_text=True)


def test_profile_protected(authenticated_client):
    response = authenticated_client.get("/auth/profile")
    assert response.status_code == 200
    assert "testuser" in response.get_data(as_text=True)