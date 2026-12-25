
from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=2000,
        description="Customer's message to the support assistant.",
    )

    conversation_id: str | None = Field(
        default=None,
        description="Existing conversation ID, if continuing a conversation.",
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot contain only whitespace.")

        return value