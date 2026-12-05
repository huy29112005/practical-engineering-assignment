"""Generate the three Bài 1 outputs from orders.csv."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path


def clean(source, destination):
    seen = set()
    accepted = []
    excluded = []
    by_customer = defaultdict(int)
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        header = next(rows)
        while True:
            line = rows.line_num + 1
            values = next(rows, None)
            if values is None:
                break
            if not values:
                continue
            row = dict(zip(header, values))
            order_id = row["order_id"]
            status = row["status"]
            amount = row.get("amount")
            currency = row["currency"]
            if order_id in seen:
                reason = "DUPLICATE"
            elif status != "COMPLETED":
                reason = "STATUS"
            elif amount is None or not amount.strip():
                reason = "MISSING_AMOUNT"
            elif not re.fullmatch(r"[+-]?[0-9]+", amount.strip()):
                # The assignment defines no exclusion code for malformed integers.
                raise ValueError(f"CSV line {line}: amount must be an integer")
            elif int(amount) < 0:
                reason = "NEGATIVE_AMOUNT"
            elif currency not in ("VND", "USD"):
                reason = "CURRENCY"
            else:
                reason = None
                customer = row["customer_id"]
                revenue = int(amount) * (24_700 if currency == "USD" else 1)
                accepted.append((order_id, customer, revenue))
                by_customer[customer] += revenue

            seen.add(order_id)
            if reason:
                excluded.append((line, order_id, reason))

    for filename, header, records in (
        ("clean.csv", ("order_id", "customer_id", "revenue_vnd"), accepted),
        ("excluded.csv", ("row", "order_id", "reason"), excluded),
    ):
        with (destination / filename).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(records)

    summary = {
        "valid_orders": len(accepted),
        "revenue_vnd": sum(by_customer.values()),
        "revenue_by_customer": dict(sorted(by_customer.items())),
    }
    (destination / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    project = Path(__file__).resolve().parents[1]
    destination = project / "outputs"
    destination.mkdir(exist_ok=True)
    clean(project / "data" / "orders.csv", destination)
