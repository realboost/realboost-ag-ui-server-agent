from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_hello_returns_hello_world():
    resp = client.get("/hello")
    assert resp.status_code == 200
    assert resp.json() == {"message": "Hello world"}


def test_health_returns_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}



def test_hello_with_name_returns_personalized_greeting():
    resp = client.get("/hello/Alice")
    assert resp.status_code == 200
    assert resp.json() == {"message": "Hello Alice"}
