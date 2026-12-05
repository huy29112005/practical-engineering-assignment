import csv
import json
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from src.data_cleaning import clean

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / "data" / "orders.csv"


class CleaningTests(unittest.TestCase):
    def test_priority_and_zero_only_customer(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            source = project / "orders.csv"
            source.write_text(
                "order_id,customer_id,status,amount,currency\n"
                "a,X,PENDING,,EUR\n"
                "a,X,COMPLETED,1,VND\n"
                "b,X,COMPLETED,,EUR\n"
                "c,X,COMPLETED,-1,EUR\n"
                "d,X,COMPLETED,0,EUR\n"
                "e,Z,COMPLETED,0,USD\n"
                "f,Y,COMPLETED,27,USD\n",
                encoding="utf-8",
            )
            clean(source, project)
            self.assertEqual((project / "excluded.csv").read_text().splitlines(), [
                "row,order_id,reason", "2,a,STATUS", "3,a,DUPLICATE",
                "4,b,MISSING_AMOUNT", "5,c,NEGATIVE_AMOUNT", "6,d,CURRENCY",
            ])
            self.assertEqual((project / "clean.csv").read_text().splitlines(), [
                "order_id,customer_id,revenue_vnd", "e,Z,0", "f,Y,666900",
            ])
            self.assertEqual(json.loads((project / "summary.json").read_text())["revenue_by_customer"], {"Y": 666_900, "Z": 0})

    def test_malformed_amounts_stop_before_writing(self):
        for value in ("1.2", "abc", "1_000"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                project = Path(directory)
                source = project / "orders.csv"
                source.write_text(
                    f"order_id,customer_id,status,amount,currency\na,X,COMPLETED,{value},VND\n"
                )
                with self.assertRaisesRegex(ValueError, "CSV line 2"):
                    clean(source, project)
                self.assertFalse((project / "clean.csv").exists())

    def test_original_dataset_and_reconciliation(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            clean(SOURCE, project)
            with (project / "clean.csv").open(newline="") as stream:
                accepted = list(csv.DictReader(stream))
            with (project / "excluded.csv").open(newline="") as stream:
                excluded = list(csv.DictReader(stream))
            with SOURCE.open(newline="") as stream:
                original = list(csv.DictReader(stream))
            self.assertEqual((len(original), len(accepted), len(excluded)), (50, 20, 30))
            self.assertEqual(Counter(row["reason"] for row in excluded), {
                "STATUS": 22, "DUPLICATE": 5, "MISSING_AMOUNT": 1, "NEGATIVE_AMOUNT": 1, "CURRENCY": 1,
            })
            excluded_lines = {int(row["row"]): row["order_id"] for row in excluded}
            self.assertEqual(len(excluded_lines), 30)
            self.assertEqual([row["order_id"] for row in accepted], [
                row["order_id"] for line, row in enumerate(original, 2) if line not in excluded_lines
            ])
            for line, order_id in excluded_lines.items():
                self.assertEqual(original[line - 2]["order_id"], order_id)
            totals = defaultdict(int)
            for row in accepted:
                totals[row["customer_id"]] += int(row["revenue_vnd"])
            self.assertEqual(dict(totals), {
                "C01": 1_890_000, "C02": 2_790_000, "C03": 1_000_000, "C04": 640_000,
                "C05": 1_180_000, "C06": 220_000, "C07": 1_236_900,
            })
            self.assertEqual(json.loads((project / "summary.json").read_text()), {
                "valid_orders": 20, "revenue_vnd": 8_956_900, "revenue_by_customer": dict(totals),
            })
