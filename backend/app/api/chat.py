
from fastapi import APIRouter, HTTPException

from app.conversation.classifier import classify_intent
from app.conversation.intents import SupportIntent
from app.conversation.schemas import SupportResponse
from app.conversation.states import ConversationState
from app.models.chat import ChatRequest
from app.services.conversation_service import (
    add_exchange,
    create_conversation,
    get_conversation,
    update_conversation_state,
    update_detected_intent,
)
from app.services.gemini_service import GeminiServiceError
from app.services.knowledge_service import search_faq


router = APIRouter(prefix="/api/v1", tags=["Chat"])

CONFIDENCE_THRESHOLD = 0.80


RESPONSES = {
    SupportIntent.ORDER_STATUS: (
        "Please share your order ID so I can help you check your order status.",
        "request_order_id",
        False,
    ),
    SupportIntent.REFUND_REQUEST: (
        "I can help with your refund request. Please share your order ID and the reason for the refund.",
        "collect_refund_details",
        False,
    ),
    SupportIntent.PRODUCT_INFORMATION: (
        "I'd be happy to help with product information. Which product or feature would you like to know about?",
        "collect_product_details",
        False,
    ),
    SupportIntent.COMPLAINT: (
        "I'm sorry you're experiencing this. Please describe the issue so I can understand how to help.",
        "collect_complaint_details",
        False,
    ),
    SupportIntent.HUMAN_ESCALATION: (
        "Your request for human support has been noted. A live agent handoff is not yet connected in this demo.",
        "human_handoff_requested",
        True,
    ),
    SupportIntent.UNKNOWN: (
        "I'm not sure I understood. Could you explain what you need help with?",
        "clarify_intent",
        False,
    ),
}


def persist_exchange(
    conversation_id: str,
    customer_message: str,
    response: SupportResponse,
) -> None:
    """Persist both sides of an exchange atomically."""

    add_exchange(
        conversation_id=conversation_id,
        customer_message=customer_message,
        assistant_message=response.response,
    )


def update_state_safely(
    conversation_id: str,
    next_state: ConversationState,
) -> None:
    """Update state only when the transition is permitted."""

    conversation = get_conversation(conversation_id)

    if conversation is None:
        raise ValueError("Conversation does not exist.")

    if conversation.current_state != next_state:
        update_conversation_state(
            conversation_id,
            next_state,
        )


@router.post("/chat", response_model=SupportResponse)
async def chat(request: ChatRequest):
    # 1. Load an existing conversation or create a new one.
    if request.conversation_id:
        conversation = get_conversation(request.conversation_id)

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        if conversation.current_state in {
            ConversationState.ESCALATED,
            ConversationState.RESOLVED,
            ConversationState.CLOSED,
        }:
            raise HTTPException(
                status_code=409,
                detail="This conversation is no longer accepting messages.",
            )
    else:
        conversation = create_conversation()

    conversation_id = conversation.conversation_id

    # 2. Classify customer intent using Gemini.
    try:
        classification = classify_intent(request.message)

    except GeminiServiceError:
        result = SupportResponse(
            conversation_id=conversation_id,
            intent=SupportIntent.UNKNOWN,
            confidence=0.0,
            response=(
                "I'm temporarily unable to process your request. "
                "Please try again in a moment."
            ),
            needs_human=False,
            next_action="retry_message",
        )

        persist_exchange(
            conversation_id,
            request.message,
            result,
        )

        return result

    intent = classification.intent
    confidence = classification.confidence

    # 3. Persist the detected intent.
    update_detected_intent(
        conversation_id,
        intent,
    )

    # 4. Handle explicit human escalation.
    if intent == SupportIntent.HUMAN_ESCALATION:
        response, next_action, needs_human = RESPONSES[intent]

        update_state_safely(
            conversation_id,
            ConversationState.ESCALATED,
        )

        result = SupportResponse(
            conversation_id=conversation_id,
            intent=intent,
            confidence=confidence,
            response=response,
            needs_human=needs_human,
            next_action=next_action,
        )

        persist_exchange(
            conversation_id,
            request.message,
            result,
        )

        return result

    # 5. Ask for clarification when confidence is low.
    if confidence < CONFIDENCE_THRESHOLD:
        if conversation.current_state == ConversationState.NEW:
            update_state_safely(
                conversation_id,
                ConversationState.COLLECTING_INFORMATION,
            )

        result = SupportResponse(
            conversation_id=conversation_id,
            intent=intent,
            confidence=confidence,
            response=(
                "I want to make sure I understand your request correctly. "
                "Could you provide a little more detail?"
            ),
            needs_human=False,
            next_action="clarify_intent",
        )

        persist_exchange(
            conversation_id,
            request.message,
            result,
        )

        return result

    # 6. Retrieve a relevant FAQ.
    try:
        faq = search_faq(request.message)

    except RuntimeError:
        result = SupportResponse(
            conversation_id=conversation_id,
            intent=SupportIntent.UNKNOWN,
            confidence=0.0,
            response=(
                "I'm temporarily unable to access the support "
                "knowledge base. Please try again shortly."
            ),
            needs_human=False,
            next_action="retry_message",
        )

        persist_exchange(
            conversation_id,
            request.message,
            result,
        )

        return result

    # 7. Prepare the customer-facing answer.
    if faq is not None:
        answer = faq["answer"]
        next_action = "faq_answered"
        next_state = ConversationState.PROCESSING
    else:
        answer, next_action, _ = RESPONSES[intent]
        next_state = ConversationState.COLLECTING_INFORMATION

    # 8. Update state and persist the exchange.
    update_state_safely(
        conversation_id,
        next_state,
    )

    result = SupportResponse(
        conversation_id=conversation_id,
        intent=intent,
        confidence=confidence,
        response=answer,
        needs_human=False,
        next_action=next_action,
    )

    persist_exchange(
        conversation_id,
        request.message,
        result,
    )

    return result