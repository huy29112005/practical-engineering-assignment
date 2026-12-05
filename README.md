## How to run

These commands were verified on Windows with Python 3.12.10. The project uses the Python standard library. Run the commands from the root folder in PowerShell.

### Part 1 — Clean orders and aggregate revenue

```powershell
python -B -m src.data_cleaning
```

The command reads `data/orders.csv` and regenerates three files in `outputs/`.

- `clean.csv` contains `order_id`, `customer_id`, and `revenue_vnd` for valid orders.
- `excluded.csv` contains `row`, `order_id`, and `reason`. The source header counts as line 1.
- `summary.json` contains `valid_orders`, `revenue_vnd`, and `revenue_by_customer`. The customer breakdown includes customers with at least one valid order.

### Parts 2 and 3 — Payment calculation v1 and v2

Both versions accept a JSON file or read JSON from standard input.

```powershell
python -B -m src.payment_v1 data/sample_v1.json
python -B -m src.payment_v2 data/sample_v2.json
Get-Content -Raw data/sample_v1.json | python -B -m src.payment_v1
Get-Content -Raw data/sample_v2.json | python -B -m src.payment_v2
```

The input is a JSON array. Each order contains `id`, `subtotal`, and `shipping`. V2 also requires `eligible`. The subtotal and shipping fee must be integers from 0 to 1,000,000,000 VND. The eligible amount must be an integer from 0 through the subtotal. For an order with invalid amounts, the result contains only its `id` and `"error": "INVALID_INPUT"`. Processing continues in input order.

V1 applies a 10% automatic discount when `subtotal` exceeds 540,000 VND. It rounds the discount down using integer division and caps it at 100,000 VND. V2 uses `eligible` for both the threshold and the discount calculation. Both versions waive the shipping fee when the original `subtotal` reaches 1,110,000 VND, and the voucher discount is always zero. The total is the full subtotal minus the discounts plus the shipping fee after any waiver.

For example, with a subtotal of 1,110,000 VND and an eligible amount of 540,000 VND, both versions waive shipping. V1 applies a 100,000 VND discount and returns a total of 1,010,000 VND. V2 returns 1,110,000 VND because the eligible amount must exceed 540,000 VND to qualify.

### Automated tests

```powershell
python -B -m unittest discover -s tests -v
```

## Actual results

- **Part 1.** Of 50 source rows, 20 orders were retained and 30 rows were excluded. Total revenue was **8,956,900 VND**. C02 ranked first with **2,790,000 VND** from orders of 190,000, 820,000, 880,000, and 900,000 VND. Exclusions comprised 22 non-completed orders, five duplicates, one missing amount, one negative amount, and one unsupported currency.
- **Parts 2 and 3.** Both sample files returned totals of 30,000 VND for S1, 30,001 VND for S2, and 569,999 VND for S3. All three orders had a shipping fee of 30,000 VND and zero automatic and voucher discounts. File input and standard input produced identical results.
- **Tests.** All 11 tests passed.

## Part 1 — Report analysis and reconciliation

<p align="center">
  <img src="docs/order-cleaning-eda.png" alt="Before and after cleaning. 50 source rows, 20 valid orders, 30 exclusions. Raw amount sum 19,680,154 in mixed currencies. Validated revenue 8,956,900 VND.">
  <br>
  <strong>Figure 1. Orders Before and After Cleaning</strong>
</p>

*Cleaning retained 20 of 50 rows (40%). Non-completed orders accounted for 22 of the 30 exclusions. The raw sum of 19,680,154 mixes currencies and includes excluded rows. After filtering and converting USD to VND, validated revenue was 8,956,900 VND.*

The draft report correctly counts 50 source rows. Its figure of 19,680,154 comes from adding the raw `amount` column across currencies, including duplicates, invalid orders, and a negative amount. The valid VND orders contributed 8,290,000 VND. The valid USD order, O006, contributed 666,900 VND after converting 27 USD at 24,700 VND per USD. Together they account for 8,956,900 VND in revenue.

Order O030 was retained at line 17 with a value of 0 VND. The first instance of O012, at line 25, was excluded for a missing amount. Its second instance, at line 42, also lacked an amount, but the duplicate rule took precedence. The unsupported currency was EUR.

To reconcile the outputs, verify that 20 retained rows plus 30 excluded rows account for all 50 source rows. Match each excluded order ID to its line in the source CSV. Group the entries in `clean.csv` by customer and check the totals against `revenue_by_customer` in `summary.json`. The sum across all seven customers matches the total revenue.

Customer-level profit requires cost of goods, operating and delivery costs, discounts, and actual return or refund costs. Allocating the promotion budget also requires a goal, a budget limit, and an estimate of the incremental effect of the promotion. Campaign history or a controlled experiment could inform that estimate. The available revenue figures do not justify assigning the entire budget to C02.

## Parts 2 and 3 — Payment calculation report

### Part 2 — Baseline behavior in v1

V1 uses the full subtotal to decide whether the order qualifies for the automatic discount and how much to deduct. For an 800,000 VND subtotal and 30,000 VND shipping, it applies an 80,000 VND discount and returns 750,000 VND. At a subtotal of 1,110,000 VND, it applies the 100,000 VND discount cap and waives shipping, leaving 1,010,000 VND to pay.

### Part 3 — Eligible amounts in v2

V2 limits the automatic discount to the eligible portion of the subtotal. If only 600,000 VND of an 800,000 VND subtotal is eligible, the discount falls to 60,000 VND and the total becomes 770,000 VND. If the eligible amount is exactly 540,000 VND, the order receives no automatic discount. Free shipping still applies when the full subtotal reaches 1,110,000 VND. When the full subtotal is eligible, v2 reproduces v1.

<p align="center">
  <img src="docs/payment-comparison.png" alt="Payment totals in VND for v1 and v2: full eligibility, 750,000 each; partial eligibility, 750,000 and 770,000; eligible amount at the discount threshold, 1,010,000 and 1,110,000.">
  <br>
  <strong>Figure 2. Payment Totals in v1 and v2</strong>
</p>

*Both versions return 750,000 VND when the full subtotal is eligible. Restricting eligibility raises the v2 total by 20,000 VND in the second case and 100,000 VND in the third. Both versions waive shipping in the third case.*

## Test Scenarios

### Part 1 — Data cleaning and revenue

- **Exclusion rules and priority.** Verify that when a row fails multiple rules, it receives the highest-priority reason. A later occurrence of an order ID is excluded as a duplicate even when its first occurrence was excluded.
- **Valid amounts and currency conversion.** Verify that valid zero-value orders are retained, customers with only zero-value orders appear in the summary, and supported foreign-currency amounts are converted to VND.
- **Malformed amounts.** Verify that invalid amount formats raise an error with the source line number before the cleaned output is written.
- **Output reconciliation.** Verify that retained and excluded rows account for the source rows, exclusion records point to the correct source lines, and customer totals reconcile with the revenue summary.

### Part 2 — Payment v1

- **Discount and shipping boundaries.** Verify behavior below, at, and above the discount threshold, discount cap, and free-shipping threshold. Check discount rounding, the final total, and that a supplied voucher does not affect the result.
- **Shipping fee limits.** Verify that valid fees at both ends of the allowed range are handled correctly and that shipping is excluded from the discount calculation.
- **Required amount validation.** Verify that missing, out-of-range, and incorrectly typed subtotals or shipping fees return an error with the original order ID.

### Part 3 — Payment v2

- **Eligible amount validation.** Verify that missing, incorrectly typed, or out-of-range eligible amounts are rejected, including amounts above the subtotal.
- **Discount and shipping independence.** Verify that the eligible amount determines the discount threshold and cap, while the full subtotal determines free shipping.
- **Existing validation rules.** Verify that invalid subtotals or shipping fees still return an error with the original order ID after the eligible field is introduced.

### Shared payment checks

- **Regression with full eligibility.** Compare every output field between v1 and v2 when the full subtotal is eligible, across boundary values and shipping fee limits.
- **Command-line input and error handling.** Verify file input and standard input for both versions. Place an invalid order between valid orders to confirm that the original order is preserved and processing continues after the error.

## Assumptions and limitations

- The source CSV follows the sample columns. Exclusion rules apply in this order: `DUPLICATE`, `STATUS`, `MISSING_AMOUNT`, `NEGATIVE_AMOUNT`, and `CURRENCY`. Later occurrences of an order ID are duplicates even if the first occurrence was excluded.
- The assignment defines five exclusion codes. For a malformed amount, such as a decimal or a value containing letters, the program reports the line number and stops before writing output if it reaches the amount check. The sample data has no such rows.
- The payment interface assumes valid JSON, a top-level array, and unique string IDs. It validates the amount fields for each order and relies on the input contract for ID uniqueness.

## AI use

Using Coding agent (Codex) helped review the assignment and sample data, find the special cases for testing, and review the code implementation. The results were verified by running the sample files through both input methods, reconciling revenue and row counts against the source CSV, and running the automated tests.
