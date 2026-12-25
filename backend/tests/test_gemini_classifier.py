import pytest

from app.conversation import classifier
from app.conversation.intents import SupportIntent
from app.conversation.schemas import IntentClassification
from app.services.gemini_service import GeminiServiceError


class FakeResponse:
    text = '{"intent": "order_status", "confidence": 0.95}'


class FakeModels:
    def __init__(self, failures=0):
        self.failures = failures
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1

        if self.calls <= self.failures:
            raise Exception("503 UNAVAILABLE")

        return FakeResponse()


class FakeClient:
    def __init__(self, failures=0):
        self.models = FakeModels(failures)


def test_classifier_retries_after_temporary_failure(monkeypatch):
    fake_client = FakeClient(failures=1)

    monkeypatch.setattr(
        classifier,
        "get_gemini_client",
        lambda: fake_client,
    )

    monkeypatch.setattr(classifier.time, "sleep", lambda seconds: None)

    result = classifier.classify_intent("Where is my order?")

    assert result.intent == SupportIntent.ORDER_STATUS
    assert result.confidence == 0.95
    assert fake_client.models.calls == 2


def test_classifier_succeeds_without_retry(monkeypatch):
    fake_client = FakeClient(failures=0)

    monkeypatch.setattr(
        classifier,
        "get_gemini_client",
        lambda: fake_client,
    )

    result = classifier.classify_intent("Where is my order?")

    assert result.intent == SupportIntent.ORDER_STATUS
    assert fake_client.models.calls == 1


def test_classifier_stops_after_max_retries(monkeypatch):
    fake_client = FakeClient(failures=10)

    monkeypatch.setattr(
        classifier,
        "get_gemini_client",
        lambda: fake_client,
    )

    monkeypatch.setattr(classifier.time, "sleep", lambda seconds: None)

    with pytest.raises(GeminiServiceError):
        classifier.classify_intent("Where is my order?")

    assert fake_client.models.calls == 3


def test_classifier_rejects_empty_message():
    with pytest.raises(ValueError):
        classifier.classify_intent("   ")