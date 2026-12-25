
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from app.conversation.intents import SupportIntent
from app.conversation.states import ConversationState


class Message(BaseModel):
    role: str = Field(
        description="Message sender: user or assistant."
    )
    content: str = Field(min_length=1)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class Conversation(BaseModel):
    conversation_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    messages: list[Message] = Field(default_factory=list)

    current_state: ConversationState = ConversationState.NEW

    detected_intent: Optional[SupportIntent] = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )