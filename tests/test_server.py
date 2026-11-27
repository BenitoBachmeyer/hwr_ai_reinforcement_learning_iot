import pytest
import server as server_module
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

@pytest.fixture
def extra_client(monkeypatch):
    """Create an isolated test client for the additional resources."""
    monkeypatch.setitem(server_module.server.config, "TESTING", True)
    server_module.room.reset()

    with server_module.server.test_client() as client:
        yield client

    server_module.room.reset()


@pytest.mark.parametrize("count", [10, 50])
def test_extra_get_returns_constant_value(extra_client, monkeypatch, count):
    """Every configured additional resource returns zero."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", count)

    for resource_id in range(count):
        response = extra_client.get(f"/extra/{resource_id}")

        assert response.status_code == 200
        assert response.get_json() == {
            "value": 0,
            "links": [],
        }


@pytest.mark.parametrize("count", [10, 50])
def test_extra_options_lists_read_only_methods(
    extra_client, monkeypatch, count
):
    """Additional resources advertise no control methods."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", count)

    response = extra_client.options(f"/extra/{count - 1}")

    assert response.status_code == 200

    allowed = {
        method.strip()
        for method in response.headers["Allow"].split(",")
    }

    assert allowed == {"GET", "HEAD", "OPTIONS"}


@pytest.mark.parametrize("count", [0, 10, 50])
@pytest.mark.parametrize("method", ["GET", "OPTIONS"])
def test_extra_upper_boundary_returns_404(
    extra_client, monkeypatch, count, method
):
    """The resource ID equal to the configured count does not exist."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", count)

    response = extra_client.open(
        f"/extra/{count}",
        method=method,
    )

    assert response.status_code == 404


@pytest.mark.parametrize("path", ["/extra/-1", "/extra/abc"])
@pytest.mark.parametrize("method", ["GET", "OPTIONS"])
def test_extra_invalid_id_returns_404(
    extra_client, monkeypatch, path, method
):
    """Negative and non-numeric resource IDs are rejected."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", 10)

    response = extra_client.open(path, method=method)

    assert response.status_code == 404


@pytest.mark.parametrize("method", ["POST", "DELETE", "PUT"])
def test_extra_control_methods_are_rejected(
    extra_client, monkeypatch, method
):
    """Unsupported methods leave both the room and resource unchanged."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", 10)

    extra_client.post("/r/17")
    before = server_module.room.snapshot()

    response = extra_client.open("/extra/0", method=method)

    assert response.status_code == 405
    assert server_module.room.snapshot() == before
    assert extra_client.get("/extra/0").get_json()["value"] == 0


@pytest.mark.parametrize("method", ["GET", "OPTIONS"])
def test_extra_read_requests_preserve_room(
    extra_client, monkeypatch, method
):
    """Reading additional resources does not modify device states."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", 10)

    extra_client.post("/r/17")
    extra_client.post("/r/42")
    extra_client.post("/r/83")
    before = server_module.room.snapshot()

    response = extra_client.open("/extra/0", method=method)

    assert response.status_code == 200
    assert server_module.room.snapshot() == before


@pytest.mark.parametrize("count", [0, 10, 50])
def test_root_lists_configured_extra_resources(
    extra_client, monkeypatch, count
):
    """Discovery contains exactly the configured resource links."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", count)

    response = extra_client.get("/")

    assert response.status_code == 200

    paths = [
        link["href"]
        for link in response.get_json()["links"]
    ]

    expected = {
        "/r/17", "/r/42", "/r/83", "/r/96",
    } | {
        f"/extra/{resource_id}"
        for resource_id in range(count)
    }

    assert set(paths) == expected
    assert len(paths) == len(expected)


@pytest.mark.parametrize("count", [10, 50])
def test_extra_values_remain_constant_after_actions_and_reset(
    extra_client, monkeypatch, count
):
    """Device actions and administrative reset leave extra values unchanged."""
    monkeypatch.setattr(server_module, "EXTRA_RESOURCES_COUNT", count)

    for path in ("/r/17", "/r/42", "/r/83"):
        assert extra_client.post(path).status_code == 200

    assert server_module.room.snapshot() == {
        "/r/17": 1,
        "/r/42": 1,
        "/r/83": 1,
        "/r/96": 0,
    }

    for resource_id in range(count):
        response = extra_client.get(f"/extra/{resource_id}")
        assert response.status_code == 200
        assert response.get_json()["value"] == 0

    assert extra_client.post("/admin/reset").status_code == 200

    for resource_id in range(count):
        response = extra_client.get(f"/extra/{resource_id}")
        assert response.status_code == 200
        assert response.get_json()["value"] == 0