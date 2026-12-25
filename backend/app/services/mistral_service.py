import os

from dotenv import load_dotenv
from mistralai.client import Mistral

load_dotenv()

API_KEY = os.getenv("MISTRAL_API_KEY")
MODEL = os.getenv("MISTRAL_MODEL", "mistral-small-latest")


class MistralConfigurationError(Exception):
    """Raised when Mistral configuration is missing."""


class MistralServiceError(Exception):
    """Raised when the Mistral API request fails."""


def get_mistral_client() -> Mistral:
    if not API_KEY:
        raise MistralConfigurationError(
            "MISTRAL_API_KEY is not configured."
        )

    return Mistral(api_key=API_KEY)


def generate_response(system_prompt: str, user_message: str) -> str:
    try:
        client = get_mistral_client()

        result = client.chat.complete(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_message,
                },
            ],
            temperature=0.2,
            max_tokens=500,
        )

        content = result.choices[0].message.content

        if not isinstance(content, str) or not content.strip():
            raise MistralServiceError(
                "Mistral returned an empty response."
            )

        return content.strip()

    except MistralConfigurationError:
        raise
    except MistralServiceError:
        raise
    except Exception as exc:
        raise MistralServiceError(
            "Unable to generate a response from Mistral."
        ) from exc