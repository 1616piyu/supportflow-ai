
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import chat as chat_module
from app.conversation.intents import SupportIntent
from app.conversation.schemas import IntentClassification
from app.conversation.states import ConversationState
from app.services.gemini_service import GeminiServiceError
from app.services import database as database_module
from app.services.database import initialize_database
from app.services.conversation_service import (
    create_conversation,
    get_conversation,
    update_conversation_state,
)


client = TestClient(app)


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):
    """Use a fresh temporary database for persistence tests."""

    test_database = tmp_path / "test_supportflow.db"

    monkeypatch.setattr(
        database_module,
        "DATABASE_PATH",
        test_database,
    )

    initialize_database()

    return test_database


def mock_classification(intent, confidence):
    return IntentClassification(
        intent=intent,
        confidence=confidence,
    )


# --------------------------------------------------
# Intent classification and response tests
# --------------------------------------------------

def test_order_status_request(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.ORDER_STATUS, 0.95
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Where is my order?"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "order_status"
    assert response.json()["next_action"] == "request_order_id"


def test_refund_request(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.REFUND_REQUEST, 0.95
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "I want a refund"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "refund_request"
    assert response.json()["next_action"] == "collect_refund_details"


def test_human_escalation_request(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.HUMAN_ESCALATION, 1.0
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "I want a human agent"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "human_escalation"
    assert response.json()["needs_human"] is True
    assert response.json()["next_action"] == "human_handoff_requested"


def test_complaint_request(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.COMPLAINT, 0.95
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Your service is terrible"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "complaint"
    assert response.json()["next_action"] == "collect_complaint_details"


def test_unknown_message_uses_clarification(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.UNKNOWN, 0.5
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Hello, can you help me?"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "unknown"
    assert response.json()["confidence"] == 0.5
    assert response.json()["needs_human"] is False
    assert response.json()["next_action"] == "clarify_intent"
    assert "more detail" in response.json()["response"]


def test_low_confidence_known_intent_uses_clarification(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.REFUND_REQUEST, 0.65
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "I need some help"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "refund_request"
    assert response.json()["next_action"] == "clarify_intent"


def test_gemini_failure_returns_retry_response(monkeypatch):
    def failing_classifier(message):
        raise GeminiServiceError("Simulated Gemini outage.")

    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        failing_classifier,
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Where is my order?"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "unknown"
    assert response.json()["confidence"] == 0.0
    assert response.json()["needs_human"] is False
    assert response.json()["next_action"] == "retry_message"
    assert "temporarily unable" in response.json()["response"]


# --------------------------------------------------
# Request validation tests
# --------------------------------------------------

def test_empty_message_is_rejected():
    response = client.post(
        "/api/v1/chat",
        json={"message": ""},
    )
    assert response.status_code == 422


def test_missing_message_is_rejected():
    response = client.post(
        "/api/v1/chat",
        json={},
    )
    assert response.status_code == 422


def test_message_over_limit_is_rejected():
    response = client.post(
        "/api/v1/chat",
        json={"message": "a" * 2001},
    )
    assert response.status_code == 422


def test_whitespace_only_message_is_rejected():
    response = client.post(
        "/api/v1/chat",
        json={"message": "       "},
    )
    assert response.status_code == 422


def test_message_whitespace_is_trimmed(monkeypatch):
    captured = {}

    def fake_classifier(message):
        captured["message"] = message

        return mock_classification(
            SupportIntent.ORDER_STATUS, 0.95
        )

    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        fake_classifier,
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "  Where is my order?  "},
    )

    assert response.status_code == 200
    assert captured["message"] == "Where is my order?"


# --------------------------------------------------
# Health and root endpoint tests
# --------------------------------------------------

def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# --------------------------------------------------
# Knowledge base tests
# --------------------------------------------------

def test_tracking_faq_returns_knowledge_base_answer(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.ORDER_STATUS, 0.95
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "How can I track my order?"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["intent"] == "order_status"
    assert data["next_action"] == "faq_answered"
    assert "tracking link" in data["response"].lower()
    assert data["needs_human"] is False


def test_refund_policy_faq_returns_knowledge_base_answer(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.REFUND_REQUEST, 0.95
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "What is the refund policy?"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["intent"] == "refund_request"
    assert data["next_action"] == "faq_answered"
    assert "refund eligibility" in data["response"].lower()
    assert data["needs_human"] is False


def test_knowledge_base_failure_returns_retry_response(monkeypatch):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.PRODUCT_INFORMATION, 0.95
        ),
    )

    def simulate_knowledge_base_failure(query):
        raise RuntimeError("Knowledge base unavailable")

    monkeypatch.setattr(
        chat_module,
        "search_faq",
        simulate_knowledge_base_failure,
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Where can I find product specifications?"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["intent"] == "unknown"
    assert data["next_action"] == "retry_message"
    assert data["needs_human"] is False


# --------------------------------------------------
# Conversation persistence tests
# --------------------------------------------------

def test_new_chat_creates_persistent_conversation(
    monkeypatch,
    isolated_database,
):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.ORDER_STATUS, 0.95
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Where is my order?"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"]

    conversation = get_conversation(data["conversation_id"])

    assert conversation is not None
    assert conversation.detected_intent == SupportIntent.ORDER_STATUS
    assert len(conversation.messages) == 2
    assert conversation.messages[0].role == "user"
    assert conversation.messages[1].role == "assistant"


def test_existing_conversation_can_continue(
    monkeypatch,
    isolated_database,
):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.ORDER_STATUS, 0.95
        ),
    )

    first_response = client.post(
        "/api/v1/chat",
        json={"message": "Where is my order?"},
    )

    conversation_id = first_response.json()["conversation_id"]

    second_response = client.post(
        "/api/v1/chat",
        json={
            "message": "My order number is ORD-123",
            "conversation_id": conversation_id,
        },
    )

    assert second_response.status_code == 200
    assert second_response.json()["conversation_id"] == conversation_id

    conversation = get_conversation(conversation_id)

    assert len(conversation.messages) == 4
    assert conversation.messages[2].content == "My order number is ORD-123"


def test_chat_rejects_unknown_conversation_id(
    isolated_database,
):
    response = client.post(
        "/api/v1/chat",
        json={
            "message": "Where is my order?",
            "conversation_id": "invalid-conversation-id",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found."


def test_escalated_conversation_rejects_new_messages(
    isolated_database,
):
    conversation = create_conversation()

    update_conversation_state(
        conversation.conversation_id,
        ConversationState.ESCALATED,
    )

    response = client.post(
        "/api/v1/chat",
        json={
            "message": "I have another question",
            "conversation_id": conversation.conversation_id,
        },
    )

    assert response.status_code == 409


def test_conversation_history_preserves_message_order(
    monkeypatch,
    isolated_database,
):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.ORDER_STATUS, 0.95
        ),
    )

    first = client.post(
        "/api/v1/chat",
        json={"message": "Where is my order?"},
    )

    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/v1/chat",
        json={
            "message": "Can you check the delivery?",
            "conversation_id": conversation_id,
        },
    )

    assert second.status_code == 200

    conversation = get_conversation(conversation_id)

    assert [message.role for message in conversation.messages] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]

    assert conversation.messages[0].content == "Where is my order?"
    assert conversation.messages[2].content == "Can you check the delivery?"


def test_gemini_failure_persists_complete_exchange(
    monkeypatch,
    isolated_database,
):
    def failing_classifier(message):
        raise GeminiServiceError("Simulated Gemini outage.")

    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        failing_classifier,
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Where is my order?"},
    )

    assert response.status_code == 200

    conversation_id = response.json()["conversation_id"]
    conversation = get_conversation(conversation_id)

    assert conversation is not None
    assert len(conversation.messages) == 2
    assert conversation.messages[0].role == "user"
    assert conversation.messages[0].content == "Where is my order?"
    assert conversation.messages[1].role == "assistant"
    assert "temporarily unable" in conversation.messages[1].content


def test_knowledge_base_failure_persists_complete_exchange(
    monkeypatch,
    isolated_database,
):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.PRODUCT_INFORMATION, 0.95
        ),
    )

    def failing_knowledge_base(query):
        raise RuntimeError("Simulated knowledge base outage.")

    monkeypatch.setattr(
        chat_module,
        "search_faq",
        failing_knowledge_base,
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Where can I find product specifications?"},
    )

    assert response.status_code == 200

    conversation_id = response.json()["conversation_id"]
    conversation = get_conversation(conversation_id)

    assert conversation is not None
    assert len(conversation.messages) == 2
    assert conversation.messages[0].role == "user"
    assert conversation.messages[1].role == "assistant"
    assert "knowledge base" in conversation.messages[1].content.lower()


def test_low_confidence_request_updates_conversation_state(
    monkeypatch,
    isolated_database,
):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.UNKNOWN, 0.5
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "Hello, can you help me?"},
    )

    assert response.status_code == 200

    conversation = get_conversation(
        response.json()["conversation_id"]
    )

    assert conversation is not None
    assert conversation.current_state == ConversationState.COLLECTING_INFORMATION
    assert len(conversation.messages) == 2


def test_human_escalation_persists_messages_and_state(
    monkeypatch,
    isolated_database,
):
    monkeypatch.setattr(
        chat_module,
        "classify_intent",
        lambda message: mock_classification(
            SupportIntent.HUMAN_ESCALATION, 1.0
        ),
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "I want to speak to a human agent"},
    )

    assert response.status_code == 200

    conversation = get_conversation(
        response.json()["conversation_id"]
    )

    assert conversation is not None
    assert conversation.current_state == ConversationState.ESCALATED
    assert len(conversation.messages) == 2
    assert conversation.messages[0].role == "user"
    assert conversation.messages[1].role == "assistant"