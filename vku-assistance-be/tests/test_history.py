import pytest

from app.history.repository import MessageNotFound


def test_messages_are_ordered_and_paginated(repo):
    for i in range(5):
        repo.add_message("alice", "user" if i % 2 == 0 else "assistant", f"m{i}")

    page1 = repo.list_messages("alice", limit=3)
    assert [m.content for m in page1.messages] == ["m4", "m3", "m2"]
    assert page1.nextCursor

    page2 = repo.list_messages("alice", limit=3, cursor=page1.nextCursor)
    assert [m.content for m in page2.messages] == ["m1", "m0"]


def test_recent_messages_are_chronological(repo):
    for i in range(4):
        repo.add_message("alice", "user", f"m{i}")
    assert [m.content for m in repo.recent_messages("alice", 2)] == ["m2", "m3"]


def test_users_are_isolated(repo):
    repo.add_message("alice", "user", "secret")
    assert repo.list_messages("bob").messages == []


def test_feedback_only_on_own_assistant_message(repo):
    msg = repo.add_message("alice", "assistant", "answer", sources=[{"source": "a.md"}])
    repo.set_feedback("alice", msg.messageId, "up")
    assert repo.list_messages("alice").messages[0].feedback == "up"

    with pytest.raises(MessageNotFound):
        repo.set_feedback("bob", msg.messageId, "down")
    user_msg = repo.add_message("alice", "user", "question")
    with pytest.raises(MessageNotFound):
        repo.set_feedback("alice", user_msg.messageId, "down")
