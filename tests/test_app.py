# tests/test_app.py
def test_create_app(app):
    assert app is not None
    assert app.config["TESTING"] is True


def test_index_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Flask Retail Analytics App" in response.get_data(as_text=True)