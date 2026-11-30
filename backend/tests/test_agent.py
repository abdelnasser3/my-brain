import json
from types import SimpleNamespace

import pytest

from app.ai import agent, llm
from app.models import Transaction


def call(name, args, cid="c1"):
    return SimpleNamespace(id=cid, function=SimpleNamespace(name=name, arguments=json.dumps(args)))


def msg(content=None, tool_calls=None):
    return SimpleNamespace(content=content, tool_calls=tool_calls)


@pytest.fixture
def script(monkeypatch):
    queue = []
    seen = []

    def fake_chat(messages, tools=None, temperature=0.3):
        seen.append(messages)
        return queue.pop(0)

    monkeypatch.setattr(llm, "chat", fake_chat)
    return queue, seen


def test_expense_flow_and_undo(client, script, db):
    queue, seen = script
    queue += [
        msg(tool_calls=[call("add_transaction", {"type": "expense", "amount": 350, "description": "Uber", "category": "Transport"})]),
        msg("Done: 350 EGP on Uber (Transport) today."),
    ]
    r = client.post("/api/chat", json={"message": "I spent 350 EGP on Uber today."}).json()
    assert r["reply"].startswith("Done")
    assert r["actions"][0]["summary"].startswith("Expense added: 350 EGP · Transport")
    tool_msg = seen[1][-1]
    assert tool_msg["role"] == "tool" and json.loads(tool_msg["content"])["ok"] is True
    assert db.query(Transaction).count() == 1

    assert client.post(f"/api/actions/{r['actions'][0]['id']}/undo").json()["ok"]
    db.expire_all()
    assert db.query(Transaction).count() == 0
    hist = client.get(f"/api/conversations/{r['conversation_id']}/messages").json()
    assert hist[1]["actions"][0]["undone"] is True


def test_validation_error_goes_back_to_model(client, script):
    queue, seen = script
    queue += [
        msg(tool_calls=[call("create_reminder", {"title": "Call Ahmed"})]),
        msg("When should I remind you?"),
    ]
    r = client.post("/api/chat", json={"message": "remind me to call Ahmed"}).json()
    payload = json.loads(seen[1][-1]["content"])
    assert payload["ok"] is False and "Ask the user" in payload["error"]
    assert r["actions"] == []


def test_delete_requires_confirmation(client, script, db):
    client.post("/api/notes", json={"content": "secret idea"})
    queue, seen = script
    queue += [msg(tool_calls=[call("delete_item", {"entity": "note", "id": 1, "confirmed": False})]), msg("Sure?")]
    client.post("/api/chat", json={"message": "delete my note"})
    assert json.loads(seen[1][-1]["content"])["result"]["needs_confirmation"] is True
    assert len(client.get("/api/notes").json()) == 1


def test_create_plan_with_subplans(client, script):
    queue, _ = script
    queue += [
        msg(tool_calls=[call("create_plan", {"title": "AI automation", "deadline": "2027-03-01", "sub_plans": [
            {"title": "Python", "sub_plans": [{"title": "Basics"}]}, {"title": "n8n"}, {"title": "Project"}]})]),
        msg("Plan created."),
    ]
    r = client.post("/api/chat", json={"message": "Create a big plan for learning AI automation"}).json()
    assert "with 4 sub-plans" in r["actions"][0]["summary"]
    tree = client.get("/api/plans").json()
    assert tree[0]["children"][0]["children"][0]["title"] == "Basics"


def test_arabic_error_message_when_no_key(client):
    r = client.post("/api/chat", json={"message": "صرفت 100 جنيه"}).json()
    assert "GROQ_API_KEY" in r["reply"] and "الـ AI" in r["reply"]


def test_history_includes_previous_actions(client, script):
    queue, seen = script
    queue += [msg(tool_calls=[call("add_note", {"content": "buy milk"})]), msg("Saved."), msg("ok")]
    r = client.post("/api/chat", json={"message": "note: buy milk"}).json()
    client.post("/api/chat", json={"message": "thanks", "conversation_id": r["conversation_id"]})
    last_history = seen[-1]
    assert any("Actions completed: Note saved" in m.get("content", "") for m in last_history if m["role"] == "assistant")
