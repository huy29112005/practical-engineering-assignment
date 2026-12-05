"""Payment v1. Run with a JSON file or pipe JSON to stdin."""
from .common import MAX_INPUT, main, payment, valid_amount


def solve(order):
    if not isinstance(order, dict):
        return {"id": None, "error": "INVALID_INPUT"}
    order_id = order.get("id")
    subtotal = order.get("subtotal")
    shipping = order.get("shipping")
    if not (valid_amount(subtotal, MAX_INPUT) and valid_amount(shipping, MAX_INPUT)):
        return {"id": order_id, "error": "INVALID_INPUT"}
    return payment(order_id, subtotal, shipping, subtotal)


if __name__ == "__main__":
    main(solve)
