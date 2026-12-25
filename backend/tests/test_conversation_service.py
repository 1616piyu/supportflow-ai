
import sqlite3

import pytest

import app.services.database as database
from app.conversation.intents import SupportIntent
from app.services.conversation_service import (
    add_exchange,
    create_conversation,
    get_conversation,
)


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):
    """Give each test its own temporary SQLite database."""

    test_database = tmp_path / "test_supportflow.db"

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        test_database,
    )

    database.initialize_database()

    return test_database


def test_add_exchange_persists_both_messages(isolated_database):
    conversation = create_conversation()

    add_exchange(
        conversation_id=conversation.conversation_id,
        customer_message="Where is my order?",
        assistant_message="Please share your order ID.",
    )

    saved = get_conversation(conversation.conversation_id)

    assert saved is not None
    assert len(saved.messages) == 2
    assert saved.messages[0].role == "user"
    assert saved.messages[0].content == "Where is my order?"
    assert saved.messages[1].role == "assistant"
    assert saved.messages[1].content == "Please share your order ID."


def test_add_exchange_updates_conversation_timestamp(isolated_database):
    conversation = create_conversation()

    add_exchange(
        conversation_id=conversation.conversation_id,
        customer_message="Hello",
        assistant_message="How can I help?",
    )

    saved = get_conversation(conversation.conversation_id)

    assert saved is not None
    assert saved.updated_at >= conversation.updated_at


def test_add_exchange_rolls_back_when_assistant_insert_fails(
    isolated_database,
):
    conversation = create_conversation()

    with database.get_connection() as connection:
        connection.execute(
            """
            CREATE TRIGGER fail_assistant_insert
            BEFORE INSERT ON messages
            WHEN NEW.role = 'assistant'
            BEGIN
                SELECT RAISE(ABORT, 'Simulated assistant insert failure');
            END;
            """
        )

    with pytest.raises(sqlite3.IntegrityError):
        add_exchange(
            conversation_id=conversation.conversation_id,
            customer_message="Where is my order?",
            assistant_message="Please share your order ID.",
        )

    saved = get_conversation(conversation.conversation_id)

    assert saved is not None
    assert saved.messages == []


def test_add_exchange_rejects_unknown_conversation(isolated_database):
    with pytest.raises(ValueError, match="Conversation does not exist"):
        add_exchange(
            conversation_id="non-existent-conversation",
            customer_message="Hello",
            assistant_message="How can I help?",
        )