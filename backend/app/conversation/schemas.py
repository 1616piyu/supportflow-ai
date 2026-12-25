
from pydantic import BaseModel, Field

from app.conversation.intents import SupportIntent


class IntentClassification(BaseModel):
    intent: SupportIntent = Field(
        description="The customer's detected support intent."
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1."
    )


class SupportResponse(BaseModel):
    conversation_id: str = Field(
        description="Unique ID of the customer conversation."
    )

    intent: SupportIntent = Field(
        description="The detected customer support intent."
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score for the detected intent."
    )

    response: str = Field(
        min_length=1,
        description="The message returned to the customer."
    )

    needs_human: bool = Field(
        description="Whether human support intervention is required."
    )

    next_action: str = Field(
        description="The next action the support system should take."
    )