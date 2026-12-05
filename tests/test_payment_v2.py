import unittest

from src.payment_v2 import solve as v2


def order(subtotal, shipping=30_000, **extra):
    return {"id": "A", "subtotal": subtotal, "shipping": shipping, **extra}


class PaymentV2Tests(unittest.TestCase):
    def test_v2_eligible_validation(self):
        for value in (-1, 101, True, False, "50", None, 50.0, 50.5, [], {}):
            with self.subTest(value=value):
                self.assertEqual(v2(order(100, eligible=value)), {"id": "A", "error": "INVALID_INPUT"})
        self.assertEqual(v2(order(100)), {"id": "A", "error": "INVALID_INPUT"})

    def test_v2_eligible_boundaries_and_shipping_priority(self):
        for eligible, discount in (
            (0, 0), (539_999, 0), (540_000, 0), (540_001, 54_000),
            (999_999, 99_999), (1_000_000, 100_000), (1_000_010, 100_000),
        ):
            with self.subTest(eligible=eligible):
                self.assertEqual(v2(order(1_110_000, eligible=eligible)), {
                    "id": "A", "automatic_discount": discount, "voucher_discount": 0,
                    "shipping": 0, "total": 1_110_000 - discount,
                })
        self.assertEqual(v2(order(1_109_999, eligible=0))["shipping"], 30_000)

    def test_v2_required_integer_inputs(self):
        for solver in (v2,):
            for key in ("subtotal", "shipping"):
                for value in (-1, 1_000_000_001, True, False, "5", None, 1.0, 0.5, [], {}):
                    with self.subTest(solver=solver.__module__, key=key, value=value):
                        data = order(10, eligible=10)
                        data[key] = value
                        self.assertEqual(solver(data), {"id": "A", "error": "INVALID_INPUT"})
                data = order(10, eligible=10)
                del data[key]
                self.assertEqual(solver(data), {"id": "A", "error": "INVALID_INPUT"})
