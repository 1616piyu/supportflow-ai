from enum import Enum


class SupportIntent(str, Enum):
    ORDER_STATUS = "order_status"
    REFUND_REQUEST = "refund_request"
    PRODUCT_INFORMATION = "product_information"
    COMPLAINT = "complaint"
    HUMAN_ESCALATION = "human_escalation"
    UNKNOWN = "unknown"


INTENT_DESCRIPTIONS = {
    SupportIntent.ORDER_STATUS: (
        "Questions about order progress, delivery, tracking, or shipment."
    ),
    SupportIntent.REFUND_REQUEST: (
        "Requests to return a product, cancel an order, or receive a refund."
    ),
    SupportIntent.PRODUCT_INFORMATION: (
        "Questions about product features, specifications, availability, or policies."
    ),
    SupportIntent.COMPLAINT: (
        "Customer dissatisfaction, negative feedback, or service complaints."
    ),
    SupportIntent.HUMAN_ESCALATION: (
        "Explicit requests to speak with a human support representative."
    ),
}
