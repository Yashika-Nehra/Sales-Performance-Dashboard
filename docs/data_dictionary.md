# Data dictionary and assumptions

## Row grain

One row represents one product line within an order. Orders can contain multiple lines. The seeded generator creates 2,400 rows over 2024 and 300 distinct synthetic customers.

| Field | Type | Meaning |
|---|---|---|
| transaction_id | Integer | Unique sales-line identifier |
| order_id | Text | Order identifier; repeated for multi-line orders |
| order_date | Date | Date the order was placed, ISO format YYYY-MM-DD |
| customer_id | Text | Synthetic customer identifier |
| region | Text | Sales region: North, South, East or West |
| product_id | Text | Product code |
| product_name | Text | Product label |
| category | Text | Product category |
| quantity | Integer | Units in the order line; must be positive |
| unit_price | Decimal | Unit price in arbitrary dataset currency units |
| discount_pct | Decimal | Discount rate from 0 to 0.30 |
| gross_sales | Decimal | quantity multiplied by unit_price before discount |
| net_sales | Decimal | gross_sales multiplied by one less discount_pct |

## Analytical rules

- The generated raw file intentionally includes a small number of duplicate lines, missing regions, invalid dates and invalid quantities to demonstrate quality checks.
- Exact duplicate rows are removed. Rows with missing/invalid dates, nonpositive quantities, nonpositive prices, out-of-range discounts or blank product/region values are excluded from analysis and counted in the quality summary.
- Currency has no real-world denomination. Amounts are rounded to two decimal places at the line level.
- Sales are measured before returns, tax and shipping because those fields are not modeled.
- Synthetic identifiers and all rows are invented for this demonstration.
