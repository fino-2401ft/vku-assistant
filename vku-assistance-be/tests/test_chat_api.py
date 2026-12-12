import json

from fastapi.testclient import TestClient


def _events(body: str) -> list[tuple[str, dict]]:
    out = []
    for block in body.replace("\r\n", "\n").split("\n\n"):
        event, data = None, None
        for line in block.split("\n"):
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data = json.loads(line[5:].strip())
        if event:
            out.append((event, data))
    return out


def test_chat_streams_and_persists(table, monkeypatch):
    from app.history import repository

    monkeypatch.setattr(repository, "get_history_repo", lambda: repository.HistoryRepository(table))
    from app.routers import chat, history

    monkeypatch.setattr(chat, "get_history_repo", lambda: repository.HistoryRepository(table))
    monkeypatch.setattr(history, "get_history_repo", lambda: repository.HistoryRepository(table))

    async def fake_answer(question, previous, result):
        result.sources = [{"source": "x.md", "section": "Article 1"}]
        yield "Hello"

    monkeypatch.setattr(chat, "answer_stream", fake_answer)

    from app.main import app

    client = TestClient(app)
    resp = client.post("/api/chat", json={"message": "What is the tuition fee?"})
    assert resp.status_code == 200
    events = _events(resp.text)
    names = [e for e, _ in events]
    assert names[0] == "meta" and "token" in names and names[-1] == "done"

    hist = client.get("/api/history").json()
    assert [m["role"] for m in hist["messages"]] == ["assistant", "user"]


def test_chat_rejects_empty_message():
    from app.main import app

    resp = TestClient(app).post("/api/chat", json={"message": "   "})
    assert resp.status_code == 422
