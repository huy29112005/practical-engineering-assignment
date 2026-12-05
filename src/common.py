"""Shared payment rules and JSON interface."""
import json
import sys

MAX_INPUT = 1_000_000_000


def valid_amount(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def payment(order_id, subtotal, shipping, discount_base):
    discount = min(discount_base // 10, 100_000) if discount_base > 540_000 else 0
    shipping = 0 if subtotal >= 1_110_000 else shipping
    return {
        "id": order_id, "automatic_discount": discount, "voucher_discount": 0,
        "shipping": shipping, "total": subtotal - discount + shipping,
    }


def main(solver):
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8-sig") as source:
            rows = json.load(source)
    else:
        rows = json.load(sys.stdin)
    if not isinstance(rows, list):
        sys.exit("Expected a JSON array")
    print(json.dumps([solver(row) for row in rows]))
