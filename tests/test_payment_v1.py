import unittest

from src.payment_v1 import solve as v1


def order(subtotal, shipping=30_000, **extra):
    return {"id": "A", "subtotal": subtotal, "shipping": shipping, **extra}


class PaymentV1Tests(unittest.TestCase):
    def test_v1_boundaries(self):
        for subtotal, discount, shipping in (
            (0, 0, 30_000), (539_999, 0, 30_000), (540_000, 0, 30_000),
            (540_001, 54_000, 30_000), (999_999, 99_999, 30_000),
            (1_000_000, 100_000, 30_000), (1_000_010, 100_000, 30_000),
            (1_109_999, 100_000, 30_000), (1_110_000, 100_000, 0),
            (1_110_001, 100_000, 0), (1_000_000_000, 100_000, 0),
        ):
            with self.subTest(subtotal=subtotal):
                self.assertEqual(v1(order(subtotal, voucher="IGNORED")), {
                    "id": "A", "automatic_discount": discount, "voucher_discount": 0,
                    "shipping": shipping, "total": subtotal - discount + shipping,
                })

    def test_shipping_endpoints_and_discount_base(self):
        self.assertEqual(v1(order(0, 0))["total"], 0)
        self.assertEqual(v1(order(540_000, 1_000_000_000))["total"], 1_000_540_000)

    def test_required_integer_inputs(self):
        solver = v1
        for key in ("subtotal", "shipping"):
            for value in (-1, 1_000_000_001, True, False, "5", None, 1.0, 0.5, [], {}):
                with self.subTest(solver=solver.__module__, key=key, value=value):
                    data = order(10)
                    data[key] = value
                    self.assertEqual(solver(data), {"id": "A", "error": "INVALID_INPUT"})
            data = order(10)
            del data[key]
            self.assertEqual(solver(data), {"id": "A", "error": "INVALID_INPUT"})
