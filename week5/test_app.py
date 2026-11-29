import json
from unittest.mock import Mock

import pytest
import requests

import app
import db


@pytest.fixture
def client(monkeypatch):
    turns = {}

    def save(session_id, user, assistant):
        turns.setdefault(session_id, []).extend([
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant},
        ])

    monkeypatch.setattr(db, "history", lambda session, limit: turns.get(session, [])[-limit:])
    monkeypatch.setattr(db, "save_turn", save)
    return app.app.test_client()


def test_prefix_and_cookie(client):
    response = client.get("/", headers={"X-Forwarded-Prefix": "/viikko5"})
    assert b'href="/viikko5/static/style.css"' in response.data
    assert b'src="/viikko5/static/app.js"' in response.data
    assert b'data-chat="/viikko5/api/chat"' in response.data
    assert "Path=/viikko5/" in response.headers["Set-Cookie"]


def test_health_returns_deployment_revision(client, monkeypatch, tmp_path):
    revision = tmp_path / "REVISION"
    revision.write_text("a" * 40 + "\n")
    monkeypatch.setattr(app, "REVISION", revision)
    assert client.get("/health").get_data(as_text=True).strip() == "a" * 40


def test_message_is_streamed_saved_and_kept_in_session(client, monkeypatch):
    response = Mock()
    response.iter_lines.return_value = [
        b'{"message":{"content":"Hello"},"done":false}',
        b'{"message":{"content":"!"},"done":true}',
    ]
    request = Mock()
    request.return_value.__enter__ = Mock(return_value=response)
    request.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(app.requests, "post", request)

    client.get("/")
    result = client.post("/api/chat", json={"message": "Hi"})
    assert [json.loads(line) for line in result.data.splitlines()] == [
        {"token": "Hello"}, {"token": "!"}, {"done": True},
    ]
    client.get("/")
    assert client.get("/api/history").get_json() == [
        {"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello!"},
    ]
    client.post("/api/chat", json={"message": "Follow-up"}).get_data()
    assert request.call_args.kwargs["json"]["messages"][-2]["content"] == "Hello!"
    fresh = app.app.test_client()
    fresh.get("/")
    assert fresh.get("/api/history").get_json() == []


@pytest.mark.parametrize("payload", [[], {}, {"message": " "}, {"message": "x" * 2001}])
def test_invalid_message(client, payload):
    client.get("/")
    assert client.post("/api/chat", json=payload).status_code == 400


def test_outage_does_not_save_partial_turn(client, monkeypatch):
    monkeypatch.setattr(app.requests, "post", Mock(side_effect=requests.ConnectionError))
    client.get("/")
    result = client.post("/api/chat", json={"message": "Hi"})
    assert "error" in json.loads(result.data)
    assert client.get("/api/history").get_json() == []


def test_demonstrate_deploy_gate():
    assert app.MODEL == "intentional-ci-failure", "Intentional deployment gate test"
