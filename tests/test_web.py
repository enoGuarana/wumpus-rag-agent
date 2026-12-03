import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_page_and_health(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Wumpus Lab" in response.data
    assert "script-src 'self'" in response.headers["Content-Security-Policy"]
    assert client.get("/healthz").json == {"status": "ok"}


def test_simulation_is_local_paired_and_has_replay(client):
    response = client.post(
        "/api/simulate", json={"episodes": 2, "seed": 42, "agents": ["rag"], "model": "ignored"}
    )
    assert response.status_code == 200
    assert set(response.json["summary"]) == {"logic", "reactive"}
    assert len(response.json["episodes"]) == 4
    assert response.json["episodes"][0]["trace"]


@pytest.mark.parametrize(
    "body",
    [
        [],
        None,
        {},
        {"episodes": 31},
        {"episodes": True},
        {"grid_size": 0},
        {"seed": -1},
        {"pit_density": "0.2"},
    ],
)
def test_invalid_input_is_controlled(client, body):
    response = client.post("/api/simulate", json=body)
    assert response.status_code == (200 if body == {} else 400)


def test_large_body_rejected(client):
    assert client.post("/api/simulate", json={"filler": "x" * 5000}).status_code == 413
