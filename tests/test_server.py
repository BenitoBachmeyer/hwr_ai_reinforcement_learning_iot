import pytest

from server import server, room


@pytest.fixture
def client():
    server.config["TESTING"] = True
    room.reset()

    with server.test_client() as client:
        yield client

    room.reset()

def test_get_resource(client):
    response = client.get("/r/17")

    assert response.status_code == 200
    assert response.get_json() == {"value": 0, "links": []}

def test_change_persists_between_requests(client):
    response = client.post("/r/17")

    assert response.status_code == 200
    assert client.get("/r/17").get_json()["value"] == 1

def test_lamp_without_power_returns_conflict(client):
    assert client.delete("/r/17").get_json()["status"] == 200

    response = client.post("/r/83")
    assert response.status_code == 409
    assert client.get("/r/83").get_json()["value"] == 0

def test_options_returns_supported_methods(client):
    response = client.options("/r/17")
    assert response.status_code == 200

    allowed = {
        method.strip()
        for method in response.headers["Allow"].split(",")
    }

    assert allowed == {"GET", "HEAD", "OPTIONS", "POST", "DELETE"}

@pytest.mark.parametrize("method", ["get", "post", "delete", "options"])
def test_unknown_resource_returns_404(client, method):
    response = getattr(client, method)("/r/999")

    assert response.status_code == 404

def test_unsupported_method_returns_405(client):
    response = client.put("/r/17")

    assert response.status_code == 405

def test_reset(client):
    client.post("/r/17")
    client.post("/r/42")
    client.post("/r/83")
    client.post("/r/96")

    response = client.post("/admin/reset")

    assert response.status_code == 200
    for path in ["/r/17", "/r/42", "/r/83", "/r/96"]:
        assert client.get(path).get_json()["value"] == 0

def test_get_root_delivers_discoverable_links(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json()["links"] == [
        {"href": "/r/17"},
        {"href": "/r/42"},
        {"href": "/r/83"},
        {"href": "/r/96"},
    ]