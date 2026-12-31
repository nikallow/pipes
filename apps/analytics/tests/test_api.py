import json

import httpx2
import pytest
from fastapi.testclient import TestClient

from analytics.main import app


def test_local():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.post("/api/v1/add", json={"a": 1}).status_code == 422
        assert client.post("/api/v1/multiply", json={"a": 2**31, "b": 1}).status_code == 422


@pytest.mark.parametrize(("op", "answer"), [("add", 13), ("multiply", 42)])
def test_generated_client(op: str, answer: int):
    def respond(req: httpx2.Request) -> httpx2.Response:
        assert req.method == "POST"
        assert req.url.path == f"/v1/{op}"
        assert json.loads(req.content) == {"a": 6, "b": 7}
        return httpx2.Response(200, json={"value": answer})

    with (
        TestClient(app) as client,
        httpx2.Client(base_url="http://engine", transport=httpx2.MockTransport(respond)) as fake,
    ):
        app.state.engine.get_httpx_client().close()
        app.state.engine.set_httpx_client(fake)
        response = client.post(f"/api/v1/{op}", json={"a": 6, "b": 7})
        assert response.status_code == 200
        assert response.json() == {"value": answer}


@pytest.mark.parametrize(("error", "status"), [(httpx2.ConnectError, 503), (httpx2.ReadTimeout, 504), (None, 502)])
def test_failure(error, status):
    def respond(req: httpx2.Request) -> httpx2.Response:
        if error:
            raise error("test")
        return httpx2.Response(200, json={"wrong": 1})

    with (
        TestClient(app) as client,
        httpx2.Client(base_url="http://engine", transport=httpx2.MockTransport(respond)) as fake,
    ):
        app.state.engine.get_httpx_client().close()
        app.state.engine.set_httpx_client(fake)
        assert client.post("/api/v1/add", json={"a": 1, "b": 2}).status_code == status
