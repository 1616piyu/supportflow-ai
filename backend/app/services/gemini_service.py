import os
import time

from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

MAX_RETRIES = 2
RETRY_DELAY_SECONDS = 2


class GeminiConfigurationError(Exception):
    """Raised when Gemini configuration is missing."""


class GeminiServiceError(Exception):
    """Raised when a Gemini API request fails."""


def get_gemini_client():
    if not API_KEY:
        raise GeminiConfigurationError(
            "GEMINI_API_KEY is not configured."
        )

    return genai.Client(api_key=API_KEY)


def is_retryable_error(error: Exception) -> bool:
    """Identify temporary provider errors that may succeed on retry."""
    message = str(error).lower()

    retryable_indicators = [
        "503",
        "unavailable",
        "429",
        "resource_exhausted",
        "rate limit",
        "500",
        "internal server error",
        "deadline exceeded",
        "timed out",
    ]

    return any(
        indicator in message
        for indicator in retryable_indicators
    )


def generate_response(system_prompt: str, user_message: str) -> str:
    if not user_message.strip():
        raise ValueError("User message cannot be empty.")

    client = get_gemini_client()

    for attempt in range(MAX_RETRIES + 1):
        try:
            result = client.models.generate_content(
                model=MODEL,
                contents=(
                    f"System instructions:\n{system_prompt}\n\n"
                    f"User message:\n{user_message}"
                ),
            )

            content = result.text

            if not isinstance(content, str) or not content.strip():
                raise GeminiServiceError(
                    "Gemini returned an empty response."
                )

            return content.strip()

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
                "Unable to generate a response from Gemini."
            ) from exc

    raise GeminiServiceError(
        "Gemini request failed after retries."
    )