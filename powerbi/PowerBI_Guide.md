# Power BI dashboard build guide

## Load and model

Import `results/sales_transactions_clean.csv` using **Get Data > Text/CSV**, or connect to the Oracle `V_SALES_CLEAN` view after loading the source table. Set `order_date` to Date, quantities and IDs to appropriate whole-number/text types, and sales fields to decimal number. Create a Date table and relate it to `order_date`.

```DAX
Date = CALENDAR ( MIN ( Sales[order_date] ), MAX ( Sales[order_date] ) )
```

Mark Date as the date table. Create Year, Month Number and Month Label columns; sort Month Label by Month Number. The dataset covers one calendar year, so year-over-year comparisons are out of scope.

## Measures

```DAX
Total Sales = SUM ( Sales[net_sales] )
Orders = DISTINCTCOUNT ( Sales[order_id] )
Average Order Value = DIVIDE ( [Total Sales], [Orders] )
Units Sold = SUM ( Sales[quantity] )
Discount Amount = SUM ( Sales[gross_sales] ) - [Total Sales]
Customers = DISTINCTCOUNT ( Sales[customer_id] )
Monthly Sales = [Total Sales]
Monthly Sales Growth % =
VAR PriorMonth = CALCULATE ( [Total Sales], DATEADD ( 'Date'[Date], -1, MONTH ) )
RETURN DIVIDE ( [Total Sales] - PriorMonth, PriorMonth )
```

Format money-like measures to two decimals and the growth measure as a percentage. These are arbitrary synthetic currency units.

## Page layout

1. KPI cards: Total Sales, Orders, Average Order Value, Units Sold and Discount Amount.
2. Monthly sales line chart: Month Label on axis and Total Sales as value.
3. Regional sales bar chart: Region and Total Sales.
4. Top products bar chart: Product Name and Total Sales, descending with a Top N filter of 10.
5. Category chart: Category and Total Sales.
6. Slicers: Date, Region, Category and Product Name.

Enable cross-filtering between visuals and add a tooltip with orders, units and average order value. Use a clear report title and label amounts as synthetic units. Validate the Power BI total against `results/summary.json`; the difference should be no more than 0.1%.
