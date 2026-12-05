import json
import subprocess
import sys
import unittest
from pathlib import Path

from src.payment_v1 import solve as v1
from src.payment_v2 import solve as v2


PROJECT = Path(__file__).resolve().parents[1]


def order(subtotal, shipping=30_000, **extra):
    return {"id": "A", "subtotal": subtotal, "shipping": shipping, **extra}


class RegressionTests(unittest.TestCase):
    def test_regression_with_full_eligibility(self):
        for base in (0, 540_000, 1_000_000, 1_110_000, 1_000_000_000):
            for subtotal in range(max(0, base - 2), min(1_000_000_000, base + 2) + 1):
                for shipping in (0, 30_000, 1_000_000_000):
                    with self.subTest(subtotal=subtotal, shipping=shipping):
                        self.assertEqual(v1(order(subtotal, shipping)), v2(order(subtotal, shipping, eligible=subtotal)))

    def test_cli_file_and_mixed_stdin(self):
        expected = [
            {"id": f"S{i}", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30_000, "total": total}
            for i, total in enumerate((30_000, 30_001, 569_999), 1)
        ]
        for script, filename in (("src.payment_v1", "sample_v1.json"), ("src.payment_v2", "sample_v2.json")):
            command = [sys.executable, '-B', '-m', script]
            fixture = PROJECT / "data" / filename
            result = subprocess.check_output([*command, str(fixture)], text=True, cwd=PROJECT)
            self.assertEqual(json.loads(result), expected)
            rows = json.loads(fixture.read_text(encoding="utf-8"))
            rows.insert(1, {"id": "BAD", "subtotal": True, "shipping": 0})
            result = subprocess.check_output(command, input=json.dumps(rows), text=True, cwd=PROJECT)
            self.assertEqual(json.loads(result), [expected[0], {"id": "BAD", "error": "INVALID_INPUT"}, *expected[1:]])
