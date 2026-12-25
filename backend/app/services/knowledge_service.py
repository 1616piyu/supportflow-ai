
import json
import re
from pathlib import Path
from typing import Optional


KNOWLEDGE_BASE_PATH = (
    Path(__file__).resolve().parents[3]
    / "knowledge_base"
    / "faqs.json"
)

MIN_RELEVANCE_SCORE = 0.60


STOP_WORDS = {
    "a", "an", "the", "is", "are", "am",
    "what", "where", "when", "why", "who",
    "how", "can", "could", "would", "should",
    "i", "me", "my", "we", "our", "you",
    "your", "it", "this", "that", "these",
    "those", "do", "does", "did", "to",
    "for", "of", "in", "on", "at", "and",
    "or", "with", "like", "please"
}


REQUIRED_FAQ_FIELDS = {
    "id": str,
    "category": str,
    "question": str,
    "answer": str,
}


class KnowledgeBaseError(RuntimeError):
    """Raised when the FAQ knowledge base is unavailable or invalid."""


def normalize_text(text: str) -> set[str]:
    """Normalize text and remove common stop words."""
    if not isinstance(text, str):
        return set()

    words = re.findall(r"\b[a-z0-9]+\b", text.lower())

    return {
        word
        for word in words
        if word not in STOP_WORDS
    }


def validate_faqs(data: object) -> list[dict]:
    """Validate the structure and contents of the FAQ knowledge base."""

    if not isinstance(data, list):
        raise KnowledgeBaseError(
            "FAQ knowledge base must contain a JSON list."
        )

    if not data:
        raise KnowledgeBaseError(
            "FAQ knowledge base cannot be empty."
        )

    validated_faqs = []
    seen_ids = set()

    for index, faq in enumerate(data):
        if not isinstance(faq, dict):
            raise KnowledgeBaseError(
                f"FAQ entry at index {index} must be a JSON object."
            )

        for field, expected_type in REQUIRED_FAQ_FIELDS.items():
            value = faq.get(field)

            if not isinstance(value, expected_type) or not value.strip():
                raise KnowledgeBaseError(
                    f"FAQ entry at index {index} has an invalid '{field}' field."
                )

        faq_id = faq["id"].strip()

        if faq_id in seen_ids:
            raise KnowledgeBaseError(
                f"Duplicate FAQ ID found: {faq_id}"
            )

        seen_ids.add(faq_id)

        keywords = faq.get("keywords", [])

        if not isinstance(keywords, list):
            raise KnowledgeBaseError(
                f"FAQ '{faq_id}' keywords must be a list."
            )

        if not all(
            isinstance(keyword, str) and keyword.strip()
            for keyword in keywords
        ):
            raise KnowledgeBaseError(
                f"FAQ '{faq_id}' contains invalid keywords."
            )

        validated_faqs.append(faq)

    return validated_faqs


def load_faqs() -> list[dict]:
    """Load and validate FAQ entries from the JSON knowledge base."""

    try:
        with open(
            KNOWLEDGE_BASE_PATH,
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

    except FileNotFoundError as exc:
        raise KnowledgeBaseError(
            "FAQ knowledge base file was not found."
        ) from exc

    except json.JSONDecodeError as exc:
        raise KnowledgeBaseError(
            "FAQ knowledge base contains invalid JSON."
        ) from exc

    except OSError as exc:
        raise KnowledgeBaseError(
            "Unable to access the FAQ knowledge base."
        ) from exc

    return validate_faqs(data)


def calculate_relevance(
    query: str,
    faq: dict,
) -> float:
    """Calculate keyword-overlap relevance."""

    if not isinstance(query, str):
        return 0.0

    if not isinstance(faq, dict):
        return 0.0

    query_words = normalize_text(query)

    searchable_text = " ".join([
        faq.get("question", ""),
        " ".join(faq.get("keywords", [])),
    ])

    faq_words = normalize_text(searchable_text)

    if not query_words or not faq_words:
        return 0.0

    matched_words = query_words.intersection(faq_words)

    return len(matched_words) / len(query_words)


def search_faq(
    query: str,
    threshold: float = MIN_RELEVANCE_SCORE,
) -> Optional[dict]:
    """Return the best matching FAQ when relevance is sufficient."""

    if not isinstance(query, str) or not query.strip():
        return None

    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not 0.0 <= threshold <= 1.0
    ):
        raise ValueError(
            "Threshold must be a number between 0 and 1."
        )

    query_words = normalize_text(query)

    # Avoid returning FAQs based on a single generic keyword.
    if len(query_words) < 2:
        return None

    faqs = load_faqs()

    best_match = None
    best_score = 0.0

    for faq in faqs:
        score = calculate_relevance(query, faq)

        if score > best_score:
            best_score = score
            best_match = faq

    if best_match is None or best_score < threshold:
        return None

    return {
        "id": best_match["id"],
        "category": best_match["category"],
        "question": best_match["question"],
        "answer": best_match["answer"],
        "relevance_score": round(best_score, 2),
    }