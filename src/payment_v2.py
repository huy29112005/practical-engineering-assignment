"""Payment v2."""
from .common import MAX_INPUT, main, payment, valid_amount


def solve(order):
    if not isinstance(order, dict):
        return {"id": None, "error": "INVALID_INPUT"}
    order_id = order.get("id")
    subtotal = order.get("subtotal")
    shipping = order.get("shipping")
    eligible = order.get("eligible")
    if not (
        valid_amount(subtotal, MAX_INPUT)
        and valid_amount(shipping, MAX_INPUT)
        and valid_amount(eligible, subtotal)
    ):
        return {"id": order_id, "error": "INVALID_INPUT"}
    return payment(order_id, subtotal, shipping, eligible)


if __name__ == "__main__":
    main(solve)
