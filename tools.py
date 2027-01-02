import re

from order import ORDERS

from datetime import date


def lookup_order_status(order_id: str) -> dict:

    if not isinstance(order_id, str):
        return {
            "success": False,
            "error": "Order ID must be a string."
        }

    order_id = order_id.strip().upper()

    if not order_id:
        return {
            "success": False,
            "error": "Order ID cannot be empty."
        }

    if not re.fullmatch(r"A\d{3}", order_id):
        return {
            "success": False,
            "order_id": order_id,
            "error": "Invalid order ID format. Expected format: A123."
        }

    order = ORDERS.get(order_id)

    if order is None:
        return {
            "success": False,
            "order_id": order_id,
            "error": "Order not found."
        }

    return {
        "success": True,
        "order_id": order_id,
        "details": order.copy()
    }


def classify_ticket_category(text: str) -> dict:

    if not isinstance(text, str) or not text.strip():
        return {
            "success": False,
            "category": None,
            "reason": "Ticket text must be a non-empty string."
        }

    text = text.lower()

    billing_keywords = [
        "payment", "charged", "invoice", "billing",
        "refund", "bank", "credit card"
    ]

    shipping_keywords = [
        "delivery", "delivered", "shipped", "shipping",
        "package", "tracking", "arrived"
    ]

    bug_keywords = [
        "crash", "error", "bug", "broken",
        "not working", "failed", "failure", "login"
    ]

    # Priority: bug > billing > shipping > other

    if any(keyword in text for keyword in bug_keywords):
        category = "bug"

    elif any(keyword in text for keyword in billing_keywords):
        category = "billing"

    elif any(keyword in text for keyword in shipping_keywords):
        category = "shipping"

    else:
        category = "other"

    return {
        "success": True,
        "category": category,
        "reason": "Category determined using keyword rules."
    }


def check_refund_eligibility(order_id: str) -> dict:

    if not isinstance(order_id, str) or not order_id.strip():
        return {
            "success": False,
            "eligible": None,
            "reason": "Order ID must be a non-empty string."
        }

    order_id = order_id.strip().upper()

    order = lookup_order_status(order_id)

    if not order.get("success"):
        return {
            "success": False,
            "eligible": None,
            "reason": "Order not found."
        }

    status = order["details"]["status"].lower()

    if status == "delivered":

        delivery_date = date.fromisoformat(
            order["details"]["delivery_date"]
        )

        days_since_delivery = (date.today() - delivery_date).days

        if 0 <= days_since_delivery <= 30:
            return {
                "success": True,
                "order_id": order_id,
                "eligible": True,
                "reason": f"Delivered {days_since_delivery} days ago. Within the 30-day refund window."
            }

        return {
            "success": True,
            "order_id": order_id,
            "eligible": False,
            "reason": "The 30-day refund window has expired or the delivery date is invalid."
        }

    return {
        "success": True,
        "order_id": order_id,
        "eligible": False,
        "reason": f"Order status is {status}. Refund is not eligible under the mock policy."
    }
