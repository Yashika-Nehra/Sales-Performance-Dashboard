-- Oracle SQL objects for Sales Performance Dashboard.
-- Load results/sales_transactions_clean.csv into SALES_TRANSACTIONS before querying.

CREATE TABLE sales_transactions (
    transaction_id NUMBER(10) NOT NULL,
    order_id       VARCHAR2(20) NOT NULL,
    order_date     DATE NOT NULL,
    customer_id    VARCHAR2(20) NOT NULL,
    region         VARCHAR2(20) NOT NULL,
    product_id     VARCHAR2(10) NOT NULL,
    product_name   VARCHAR2(100) NOT NULL,
    category       VARCHAR2(40) NOT NULL,
    quantity       NUMBER(8) NOT NULL CHECK (quantity > 0),
    unit_price     NUMBER(12,2) NOT NULL CHECK (unit_price > 0),
    discount_pct   NUMBER(5,4) NOT NULL CHECK (discount_pct BETWEEN 0 AND 0.30),
    gross_sales    NUMBER(14,2) NOT NULL,
    net_sales      NUMBER(14,2) NOT NULL,
    CONSTRAINT pk_sales_transactions PRIMARY KEY (transaction_id)
);

CREATE OR REPLACE VIEW v_sales_clean AS
SELECT transaction_id, order_id, order_date, customer_id, region,
       product_id, product_name, category, quantity, unit_price,
       discount_pct, gross_sales, net_sales,
       TRUNC(order_date, 'MM') AS sales_month
FROM sales_transactions;

-- Overall project KPIs
SELECT COUNT(DISTINCT order_id) AS total_orders,
       COUNT(*) AS transaction_lines,
       SUM(quantity) AS units_sold,
       ROUND(SUM(net_sales), 2) AS total_net_sales,
       ROUND(SUM(net_sales) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS average_order_value,
       ROUND(SUM(gross_sales - net_sales), 2) AS discount_amount
FROM v_sales_clean;

-- Monthly trend and prior-month change
SELECT sales_month,
       ROUND(SUM(net_sales), 2) AS net_sales,
       COUNT(DISTINCT order_id) AS orders,
       ROUND(100 * (SUM(net_sales) / NULLIF(LAG(SUM(net_sales)) OVER (ORDER BY sales_month), 0) - 1), 2) AS growth_pct
FROM v_sales_clean
GROUP BY sales_month
ORDER BY sales_month;

-- Regional comparison
SELECT region, ROUND(SUM(net_sales), 2) AS net_sales,
       COUNT(DISTINCT order_id) AS orders, SUM(quantity) AS units_sold
FROM v_sales_clean
GROUP BY region
ORDER BY net_sales DESC;

-- Top 10 products
SELECT product_id, product_name, category, net_sales, orders, units_sold
FROM (
    SELECT product_id, product_name, category,
           ROUND(SUM(net_sales), 2) AS net_sales,
           COUNT(DISTINCT order_id) AS orders, SUM(quantity) AS units_sold,
           ROW_NUMBER() OVER (ORDER BY SUM(net_sales) DESC) AS rn
    FROM v_sales_clean
    GROUP BY product_id, product_name, category
)
WHERE rn <= 10
ORDER BY net_sales DESC;

-- Data-quality checks: duplicates, nulls and formula drift
SELECT transaction_id, COUNT(*) AS duplicate_count
FROM sales_transactions
GROUP BY transaction_id
HAVING COUNT(*) > 1;

SELECT COUNT(*) AS invalid_amount_rows
FROM sales_transactions
WHERE ABS(net_sales - ROUND(gross_sales * (1 - discount_pct), 2)) > 0.01;

-- Independently reconcile dimensions to the fact total
SELECT 'TOTAL' AS check_name, ROUND(SUM(net_sales), 2) AS net_sales FROM v_sales_clean
UNION ALL
SELECT 'MONTHLY', ROUND(SUM(month_total), 2)
FROM (SELECT sales_month, SUM(net_sales) AS month_total FROM v_sales_clean GROUP BY sales_month)
UNION ALL
SELECT 'REGIONAL', ROUND(SUM(region_total), 2)
FROM (SELECT region, SUM(net_sales) AS region_total FROM v_sales_clean GROUP BY region);
