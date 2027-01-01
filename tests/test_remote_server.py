from fastapi.testclient import TestClient

from centro.remote.server import create_app


class _Control:
    def __init__(self) -> None:
        self.commands = []

    def state(self) -> dict:
        return {"status": "stopped"}

    def command(self, name, value) -> None:
        self.commands.append((name, value))

    def library(self, query, kind) -> list[dict]:
        return [{"id": "1", "kind": kind or "movie", "title": query, "subtitle": ""}]


def test_only_a_paired_phone_can_control() -> None:
    control = _Control()
    client = TestClient(create_app("123456", control))
    assert client.post("/api/command", json={"name": "stop"}).status_code == 401
    assert client.post("/api/pair", json={"pin": "000000"}).status_code == 403
    token = client.post("/api/pair", json={"pin": "123456"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"name": "seek", "value": 10}
    assert client.post("/api/command", json=body, headers=headers).status_code == 202
    assert control.commands == [("seek", 10.0)]
    with client.websocket_connect("/ws") as socket:
        socket.send_text(token)
        assert socket.receive_json() == {"status": "stopped"}


def test_pairing_locks_after_five_wrong_pins() -> None:
    client = TestClient(create_app("123456", _Control()))
    for _ in range(5):
        client.post("/api/pair", json={"pin": "000000"})
    assert client.post("/api/pair", json={"pin": "123456"}).status_code == 429


def test_the_remote_page_is_served_without_pairing() -> None:
    page = TestClient(create_app("123456", _Control())).get("/")
    assert page.status_code == 200
    assert "<html" in page.text


def test_the_library_needs_pairing() -> None:
    client = TestClient(create_app("123456", _Control()))
    assert client.get("/api/library").status_code == 401
    token = client.post("/api/pair", json={"pin": "123456"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    rows = client.get("/api/library?q=sintel&kind=movie", headers=headers).json()
    assert rows[0]["title"] == "sintel"
    assert client.get("/api/library?kind=nope", headers=headers).status_code == 422
