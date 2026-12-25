
from datetime import datetime, timezone
from typing import Optional

from app.conversation.intents import SupportIntent
from app.conversation.states import ConversationState, can_transition
from app.models.conversation import Conversation, Message
from app.services.database import get_connection


def create_conversation() -> Conversation:
    """Create and persist a new conversation."""

    conversation = Conversation()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO conversations (
                conversation_id,
                current_state,
                detected_intent,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                conversation.conversation_id,
                conversation.current_state.value,
                None,
                conversation.created_at.isoformat(),
                conversation.updated_at.isoformat(),
            ),
        )

    return conversation


def get_conversation(
    conversation_id: str,
) -> Optional[Conversation]:
    """Retrieve a conversation and its complete message history."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM conversations
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if row is None:
            return None

        message_rows = connection.execute(
            """
            SELECT role, content, timestamp
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id
            """,
            (conversation_id,),
        ).fetchall()

    messages = [
        Message(
            role=message["role"],
            content=message["content"],
            timestamp=datetime.fromisoformat(message["timestamp"]),
        )
        for message in message_rows
    ]

    return Conversation(
        conversation_id=row["conversation_id"],
        messages=messages,
        current_state=ConversationState(row["current_state"]),
        detected_intent=(
            SupportIntent(row["detected_intent"])
            if row["detected_intent"]
            else None
        ),
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
    )


def add_message(
    conversation_id: str,
    role: str,
    content: str,
) -> Message:
    """Save a message to an existing conversation."""

    message = Message(
        role=role,
        content=content,
    )

    with get_connection() as connection:
        conversation = connection.execute(
            """
            SELECT conversation_id
            FROM conversations
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if conversation is None:
            raise ValueError("Conversation does not exist.")

        connection.execute(
            """
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                timestamp
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                conversation_id,
                message.role,
                message.content,
                message.timestamp.isoformat(),
            ),
        )

        connection.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE conversation_id = ?
            """,
            (
                message.timestamp.isoformat(),
                conversation_id,
            ),
        )

    return message


def update_conversation_state(
    conversation_id: str,
    next_state: ConversationState,
) -> Conversation:
    """Validate and persist a conversation state transition."""

    conversation = get_conversation(conversation_id)

    if conversation is None:
        raise ValueError("Conversation does not exist.")

    if not can_transition(
        conversation.current_state,
        next_state,
    ):
        raise ValueError(
            f"Invalid transition: "
            f"{conversation.current_state.value} "
            f"-> {next_state.value}"
        )

    now = datetime.now(timezone.utc)

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE conversations
            SET current_state = ?, updated_at = ?
            WHERE conversation_id = ?
            """,
            (
                next_state.value,
                now.isoformat(),
                conversation_id,
            ),
        )

    return get_conversation(conversation_id)


def update_detected_intent(
    conversation_id: str,
    intent: SupportIntent,
) -> Conversation:
    """Persist the latest detected customer intent."""

    now = datetime.now(timezone.utc)

    with get_connection() as connection:
        result = connection.execute(
            """
            UPDATE conversations
            SET detected_intent = ?, updated_at = ?
            WHERE conversation_id = ?
            """,
            (
                intent.value,
                now.isoformat(),
                conversation_id,
            ),
        )

        if result.rowcount == 0:
            raise ValueError("Conversation does not exist.")

    return get_conversation(conversation_id)

def add_exchange(
    conversation_id: str,
    customer_message: str,
    assistant_message: str,
) -> tuple[Message, Message]:
    """Persist both sides of an exchange in one database transaction."""

    now = datetime.now(timezone.utc)

    user_message = Message(
        role="user",
        content=customer_message,
        timestamp=now,
    )

    bot_message = Message(
        role="assistant",
        content=assistant_message,
        timestamp=now,
    )

    with get_connection() as connection:
        conversation = connection.execute(
            """
            SELECT conversation_id
            FROM conversations
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        ).fetchone()

        if conversation is None:
            raise ValueError("Conversation does not exist.")

        connection.executemany(
            """
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                timestamp
            )
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    conversation_id,
                    user_message.role,
                    user_message.content,
                    user_message.timestamp.isoformat(),
                ),
                (
                    conversation_id,
                    bot_message.role,
                    bot_message.content,
                    bot_message.timestamp.isoformat(),
                ),
            ],
        )

        connection.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE conversation_id = ?
            """,
            (now.isoformat(), conversation_id),
        )

    return user_message, bot_message