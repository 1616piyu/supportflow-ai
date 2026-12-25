import json
import time

from google import genai
from google.genai import types

from app.conversation.intents import SupportIntent
from app.conversation.schemas import IntentClassification
from app.services.gemini_service import (
    GeminiConfigurationError,
    GeminiServiceError,
    get_gemini_client,
    MODEL,
    is_retryable_error,
)

SYSTEM_PROMPT = """
You are the intent classifier for SupportFlow AI.

Classify the customer's message into exactly one of these intents:

- order_status: Questions about tracking, delivery, or order progress.
- refund_request: Requests for refunds, returns, or cancellations.
- product_information: Questions about products, features, or policies.
- complaint: Customer dissatisfaction or negative feedback.
- human_escalation: Explicit requests to speak to a human agent.
- unknown: Unclear or unrelated requests.

Rules:
1. Never invent order details or customer information.
2. Choose unknown when the intent is unclear.
3. Return a confidence score between 0 and 1.
4. Return only the required JSON fields.
"""

MAX_RETRIES = 2
RETRY_DELAY_SECONDS = 2


def classify_intent(message: str) -> IntentClassification:
    if not message or not message.strip():
        raise ValueError("Customer message cannot be empty.")

    client = get_gemini_client()

    for attempt in range(MAX_RETRIES + 1):
        try:
            result = client.models.generate_content(
                model=MODEL,
                contents=message,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=IntentClassification,
                    temperature=0.1,
                ),
            )

            if not result.text:
                raise GeminiServiceError(
                    "Gemini returned an empty classification."
                )

            data = json.loads(result.text)

            return IntentClassification.model_validate(data)

        except (GeminiConfigurationError, ValueError):
            raise

        except GeminiServiceError:
            raise

        except Exception as exc:
            if (
                attempt < MAX_RETRIES
                and is_retryable_error(exc)
            ):
                time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))
                continue

            raise GeminiServiceError(
                "Unable to classify customer intent."
            ) from exc

    raise GeminiServiceError(
        "Gemini classification failed after retries."
    )