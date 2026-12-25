HIGH_CONFIDENCE_THRESHOLD = 0.80
MEDIUM_CONFIDENCE_THRESHOLD = 0.60

HUMAN_ESCALATION_KEYWORDS = [
    "human",
    "real person",
    "live agent",
    "speak to someone",
    "talk to someone",
    "customer representative",
]

REQUIRED_INFORMATION = {
    "order_status": ["order_id"],
    "refund_request": ["order_id", "reason"],
}

def determine_action(intent: str, confidence: float) -> str:
    if intent == "human_escalation":
        return "escalate"

    if confidence >= HIGH_CONFIDENCE_THRESHOLD:
        return "handle"

    if confidence >= MEDIUM_CONFIDENCE_THRESHOLD:
        return "clarify"

    return "fallback"
