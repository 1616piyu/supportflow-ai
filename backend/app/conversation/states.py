
from enum import Enum


class ConversationState(str, Enum):
    NEW = "new"
    COLLECTING_INFORMATION = "collecting_information"
    PROCESSING = "processing"
    WAITING_FOR_CUSTOMER = "waiting_for_customer"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


ALLOWED_TRANSITIONS = {
    ConversationState.NEW: [
        ConversationState.COLLECTING_INFORMATION,
        ConversationState.PROCESSING,
        ConversationState.ESCALATED,
        ConversationState.CLOSED,
    ],
    ConversationState.COLLECTING_INFORMATION: [
        ConversationState.PROCESSING,
        ConversationState.WAITING_FOR_CUSTOMER,
        ConversationState.ESCALATED,
        ConversationState.CLOSED,
    ],
    ConversationState.PROCESSING: [
        ConversationState.COLLECTING_INFORMATION,
        ConversationState.WAITING_FOR_CUSTOMER,
        ConversationState.ESCALATED,
        ConversationState.RESOLVED,
    ],
    ConversationState.WAITING_FOR_CUSTOMER: [
        ConversationState.COLLECTING_INFORMATION,
        ConversationState.PROCESSING,
        ConversationState.ESCALATED,
        ConversationState.CLOSED,
    ],
    ConversationState.ESCALATED: [
        ConversationState.RESOLVED,
        ConversationState.CLOSED,
    ],
    ConversationState.RESOLVED: [
        ConversationState.CLOSED,
    ],
    ConversationState.CLOSED: [],
}


def can_transition(
    current_state: ConversationState,
    next_state: ConversationState,
) -> bool:
    return next_state in ALLOWED_TRANSITIONS.get(current_state, [])