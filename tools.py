
import re

from order import ORDERS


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
