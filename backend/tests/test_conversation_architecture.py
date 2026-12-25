
from app.conversation.intents import SupportIntent
from app.conversation.rules import determine_action
from app.conversation.schemas import SupportResponse
from app.conversation.states import ConversationState, can_transition
from app.models.conversation import Conversation, Message


def test_all_five_support_intents_exist():
    assert len(SupportIntent) == 6


def test_confidence_rules():
    assert determine_action("order_status", 0.90) == "handle"
    assert determine_action("refund_request", 0.70) == "clarify"
    assert determine_action("complaint", 0.40) == "fallback"


def test_human_escalation_is_immediate():
    assert determine_action("human_escalation", 0.30) == "escalate"


def test_valid_conversation_transition():
    assert can_transition(
        ConversationState.NEW,
        ConversationState.PROCESSING,
    )


def test_closed_conversation_cannot_restart():
    assert not can_transition(
        ConversationState.CLOSED,
        ConversationState.PROCESSING,
    )


def test_conversation_has_unique_id():
    first = Conversation()
    second = Conversation()

    assert first.conversation_id != second.conversation_id


def test_message_creation():
    message = Message(role="user", content="Where is my order?")

    assert message.role == "user"
    assert message.content == "Where is my order?"
    assert message.timestamp is not None


def test_structured_support_response():
    result = SupportResponse(
        conversation_id="test-conversation-001",
        intent=SupportIntent.ORDER_STATUS,
        confidence=0.95,
        response="Please share your order ID.",
        needs_human=False,
        next_action="request_order_id",
    )

    assert result.conversation_id == "test-conversation-001"
    assert result.intent == SupportIntent.ORDER_STATUS
    assert result.confidence == 0.95
    assert result.needs_human is False
    assert result.next_action == "request_order_id"