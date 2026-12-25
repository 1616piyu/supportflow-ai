
import json

import pytest

from app.services import knowledge_service
from app.services.knowledge_service import (
    KnowledgeBaseError,
    calculate_relevance,
    load_faqs,
    search_faq,
)


def test_load_faqs_returns_five_entries():
    faqs = load_faqs()

    assert len(faqs) == 5


@pytest.mark.parametrize(
    ("query", "expected_id"),
    [
        ("How can I track my order?", "faq_001"),
        ("What is the refund policy?", "faq_002"),
        ("How can I return a product?", "faq_003"),
        ("Where can I find product features?", "faq_004"),
        ("How can I contact customer support?", "faq_005"),
    ],
)
def test_search_faq_returns_correct_match(query, expected_id):
    result = search_faq(query)

    assert result is not None
    assert result["id"] == expected_id
    assert result["relevance_score"] >= 0.30


def test_search_faq_returns_none_for_unrelated_query():
    result = search_faq(
        "What is the weather like today?"
    )

    assert result is None


def test_search_faq_returns_none_for_empty_query():
    assert search_faq("   ") is None


def test_search_faq_rejects_invalid_threshold():
    with pytest.raises(ValueError):
        search_faq("refund policy", threshold=1.5)


def test_calculate_relevance_returns_zero_for_no_overlap():
    faq = {
        "question": "How can I track my order?",
        "keywords": ["tracking", "delivery"],
    }

    score = calculate_relevance(
        "What is the weather?",
        faq,
    )

    assert score == 0.0


def test_load_faqs_rejects_non_list_json(monkeypatch, tmp_path):
    faq_file = tmp_path / "faqs.json"
    faq_file.write_text(
        json.dumps({"faqs": []}),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        faq_file,
    )

    with pytest.raises(KnowledgeBaseError, match="JSON list"):
        load_faqs()


def test_load_faqs_rejects_invalid_json(monkeypatch, tmp_path):
    faq_file = tmp_path / "faqs.json"
    faq_file.write_text(
        '{"id": "faq_001", invalid json',
        encoding="utf-8",
    )

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        faq_file,
    )

    with pytest.raises(KnowledgeBaseError, match="invalid JSON"):
        load_faqs()


def test_load_faqs_rejects_missing_file(monkeypatch, tmp_path):
    missing_file = tmp_path / "missing.json"

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        missing_file,
    )

    with pytest.raises(KnowledgeBaseError, match="not found"):
        load_faqs()


def test_load_faqs_rejects_empty_list(monkeypatch, tmp_path):
    faq_file = tmp_path / "faqs.json"
    faq_file.write_text("[]", encoding="utf-8")

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        faq_file,
    )

    with pytest.raises(KnowledgeBaseError, match="cannot be empty"):
        load_faqs()


def test_load_faqs_rejects_missing_required_field(monkeypatch, tmp_path):
    faq_data = [
        {
            "id": "faq_001",
            "category": "orders",
            "question": "How can I track my order?",
            "keywords": ["tracking"],
        }
    ]

    faq_file = tmp_path / "faqs.json"
    faq_file.write_text(
        json.dumps(faq_data),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        faq_file,
    )

    with pytest.raises(KnowledgeBaseError, match="answer"):
        load_faqs()


def test_load_faqs_rejects_duplicate_ids(monkeypatch, tmp_path):
    faq_data = [
        {
            "id": "faq_001",
            "category": "orders",
            "question": "How can I track my order?",
            "answer": "Use your tracking link.",
            "keywords": ["tracking"],
        },
        {
            "id": "faq_001",
            "category": "refunds",
            "question": "How can I request a refund?",
            "answer": "Contact support.",
            "keywords": ["refund"],
        },
    ]

    faq_file = tmp_path / "faqs.json"
    faq_file.write_text(
        json.dumps(faq_data),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        faq_file,
    )

    with pytest.raises(KnowledgeBaseError, match="Duplicate FAQ ID"):
        load_faqs()


def test_load_faqs_rejects_invalid_keywords(monkeypatch, tmp_path):
    faq_data = [
        {
            "id": "faq_001",
            "category": "orders",
            "question": "How can I track my order?",
            "answer": "Use your tracking link.",
            "keywords": "tracking",
        }
    ]

    faq_file = tmp_path / "faqs.json"
    faq_file.write_text(
        json.dumps(faq_data),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        faq_file,
    )

    with pytest.raises(KnowledgeBaseError, match="must be a list"):
        load_faqs()


def test_load_faqs_rejects_non_object_entry(monkeypatch, tmp_path):
    faq_file = tmp_path / "faqs.json"
    faq_file.write_text(
        json.dumps(["invalid FAQ entry"]),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        knowledge_service,
        "KNOWLEDGE_BASE_PATH",
        faq_file,
    )

    with pytest.raises(KnowledgeBaseError, match="JSON object"):
        load_faqs()


def test_search_faq_rejects_boolean_threshold():
    with pytest.raises(ValueError):
        search_faq("refund policy", threshold=True)