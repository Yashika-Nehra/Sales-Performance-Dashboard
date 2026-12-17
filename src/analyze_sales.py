"""Clean synthetic sales rows, calculate KPIs and save reconciled outputs."""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "sales_transactions.csv"
RESULTS = ROOT / "results"
TOLERANCE = 0.001


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(RAW)
    raw_rows = len(raw)
    duplicate_mask = raw.duplicated()
    dedup = raw.loc[~duplicate_mask].copy()
    dedup["order_date"] = pd.to_datetime(dedup["order_date"], errors="coerce")
    numeric = ["quantity", "unit_price", "discount_pct", "gross_sales", "net_sales"]
    for col in numeric:
        dedup[col] = pd.to_numeric(dedup[col], errors="coerce")
    valid = (
        dedup["order_date"].notna()
        & dedup["quantity"].gt(0)
        & dedup["unit_price"].gt(0)
        & dedup["discount_pct"].between(0, .30)
        & dedup["region"].fillna("").str.strip().ne("")
        & dedup["product_id"].fillna("").str.strip().ne("")
    )
    rejected_rows = int((~valid).sum())
    clean = dedup.loc[valid].copy()
    clean["month"] = clean["order_date"].dt.to_period("M").astype(str)
    clean.to_csv(RESULTS / "sales_transactions_clean.csv", index=False, date_format="%Y-%m-%d")

    total_sales = round(float(clean["net_sales"].sum()), 2)
    orders = int(clean["order_id"].nunique())
    summary = {
        "dataset_type": "synthetic demonstration data",
        "raw_rows": raw_rows,
        "duplicate_rows_removed": int(duplicate_mask.sum()),
        "invalid_rows_excluded": rejected_rows,
        "clean_rows": int(len(clean)),
        "total_net_sales": total_sales,
        "total_orders": orders,
        "average_order_value": round(total_sales / orders, 2),
        "units_sold": int(clean["quantity"].sum()),
        "discount_amount": round(float((clean["gross_sales"] - clean["net_sales"]).sum()), 2),
        "unique_customers": int(clean["customer_id"].nunique()),
        "currency_note": "arbitrary synthetic currency units; no real currency is represented",
    }
    monthly = clean.groupby("month", as_index=False).agg(net_sales=("net_sales", "sum"), orders=("order_id", "nunique"), units=("quantity", "sum"))
    monthly["net_sales"] = monthly["net_sales"].round(2)
    monthly["sales_growth_pct"] = monthly["net_sales"].pct_change().mul(100).round(2)
    by_region = clean.groupby("region", as_index=False).agg(net_sales=("net_sales", "sum"), orders=("order_id", "nunique"), units=("quantity", "sum"))
    by_product = clean.groupby(["product_id", "product_name", "category"], as_index=False).agg(net_sales=("net_sales", "sum"), orders=("order_id", "nunique"), units=("quantity", "sum")).sort_values("net_sales", ascending=False)
    for table in [by_region, by_product]:
        table["net_sales"] = table["net_sales"].round(2)
    monthly.to_csv(RESULTS / "monthly_sales.csv", index=False)
    by_region.to_csv(RESULTS / "regional_sales.csv", index=False)
    by_product.to_csv(RESULTS / "product_sales.csv", index=False)

    totals = {
        "transaction_total": round(float(clean.net_sales.sum()), 2),
        "monthly_aggregate_total": round(float(monthly.net_sales.sum()), 2),
        "regional_aggregate_total": round(float(by_region.net_sales.sum()), 2),
        "product_aggregate_total": round(float(by_product.net_sales.sum()), 2),
    }
    errors = {k: round(abs(v - total_sales) / max(abs(total_sales), 1), 8) for k, v in totals.items()}
    checks = {k: value <= TOLERANCE for k, value in errors.items()}
    reconciliation = {"tolerance_pct": TOLERANCE * 100, "totals": totals, "relative_error": errors, "passed": checks, "all_passed": all(checks.values())}
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (RESULTS / "reconciliation.json").write_text(json.dumps(reconciliation, indent=2), encoding="utf-8")

    # Lightweight SVG figures are created directly so the analysis has no plotting dependency.
    def bar_svg(rows, label_key, value_key, title, filename, color):
        rows = list(rows)
        width, row_h, left, right, top = 900, 34, 220, 35, 75
        height = top + 34 * len(rows) + 45
        maximum = max(float(r[value_key]) for r in rows) or 1
        svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
               '<rect width="100%" height="100%" fill="#ffffff"/>',
               f'<text x="24" y="38" font-family="Arial" font-size="22" font-weight="700" fill="#172554">{title}</text>']
        for i, r in enumerate(rows):
            y = top + i * row_h
            label = str(r[label_key]).replace('&','&amp;').replace('<','&lt;')
            length = (width - left - right) * float(r[value_key]) / maximum
            svg.extend([f'<text x="{left-12}" y="{y+18}" text-anchor="end" font-family="Arial" font-size="13" fill="#334155">{label}</text>',
                        f'<rect x="{left}" y="{y}" width="{length:.1f}" height="22" rx="4" fill="{color}"/>',
                        f'<text x="{left+length+8:.1f}" y="{y+16}" font-family="Arial" font-size="12" fill="#334155">{float(r[value_key]):,.0f}</text>'])
        svg.append('</svg>')
        (RESULTS / filename).write_text('\n'.join(svg), encoding='utf-8')

    bar_svg(monthly.to_dict('records'), 'month', 'net_sales', 'Monthly net sales', 'monthly_sales.svg', '#1d4ed8')
    bar_svg(by_region.sort_values('net_sales').to_dict('records'), 'region', 'net_sales', 'Net sales by region', 'regional_sales.svg', '#0f766e')
    bar_svg(by_product.head(10).sort_values('net_sales').to_dict('records'), 'product_name', 'net_sales', 'Top 10 products by net sales', 'top_products.svg', '#7c3aed')
    print(json.dumps({"summary": summary, "reconciliation": reconciliation}, indent=2))
    if not reconciliation["all_passed"]:
        raise SystemExit("A sales reconciliation check failed")


if __name__ == "__main__":
    main()
