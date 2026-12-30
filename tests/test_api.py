"""Tests for the API. A fake model replaces Claude, so they are free and always give the same result."""

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import app.agent as agent_file
from app.api import api

client = TestClient(api)


def login(name):
    return {"Authorization": f"Bearer {name}-demo"}


class FakeClaude:
    """Asks for a compressor kit once, then answers with what the tool said."""

    def invoke(self, messages):
        if messages[-1].type == "tool":
            return AIMessage(messages[-1].text)
        return AIMessage("", tool_calls=[{"name": "order_part", "args": {"part": "compressor kit"}, "id": "1"}])


@pytest.fixture(autouse=True)
def fake_claude(monkeypatch):
    monkeypatch.setattr(agent_file, "model", FakeClaude())


def ask():
    return client.post("/ask", json={"text": "order a compressor kit"}, headers=login("tech")).json()


def test_unknown_login_is_refused():
    assert client.post("/ask", json={"text": "hi"}, headers=login("hacker")).status_code == 401


def test_big_order_waits_and_only_a_manager_can_approve():
    waiting = ask()
    assert waiting["status"] == "waiting for manager"
    url = f"/approve/{waiting['conversation']}"
    assert client.post(url, json={"approve": True}, headers=login("tech")).status_code == 403
    done = client.post(url, json={"approve": True}, headers=login("manager")).json()
    assert done["status"] == "done" and done["message"].startswith("Ordered")
    assert client.post(url, json={"approve": True}, headers=login("manager")).status_code == 409


def test_manager_can_refuse():
    done = client.post(f"/approve/{ask()['conversation']}", json={"approve": False}, headers=login("manager")).json()
    assert "refused" in done["message"]
