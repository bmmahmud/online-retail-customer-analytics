"""
02_eda_and_insights.py
-----------------------
Exploratory analysis + business insight generation for the cleaned
Online Retail II dataset. Produces:
  - PNG charts in visualizations/
  - data/cleaned/customer_rfm.csv        (customer-level RFM + segment)
  - data/cleaned/monthly_revenue.csv
  - data/cleaned/business_findings.md    (quantified findings, plain text)

Run:
    python3 02_eda_and_insights.py
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from pathlib import Path

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 130
plt.rcParams["savefig.bbox"] = "tight"

ROOT = Path(__file__).resolve().parents[1]
CLEANED = ROOT / "data" / "cleaned" / "online_retail_cleaned.csv"
VIZ = ROOT / "visualizations"
VIZ.mkdir(exist_ok=True, parents=True)

findings = []  # collect (title, text) tuples for business_findings.md


def money(x):
    return f"£{x:,.0f}"


def main():
    df = pd.read_csv(CLEANED, parse_dates=["InvoiceDate"])
    df["CustomerIDStr"] = df["CustomerIDStr"].astype(str)

    sales = df[~df["IsCancelled"]].copy()          # gross, non-cancelled lines
    cust_df = df[df["CustomerIDStr"] != "GUEST"].copy()  # identifiable customers only (for RFM etc.)

    # =====================================================================
    # 1. HEADLINE METRICS
    # =====================================================================
    total_revenue = df["Revenue"].sum()             # net of cancellations
    gross_revenue = sales["Revenue"].sum()
    cancelled_revenue = df.loc[df["IsCancelled"], "Revenue"].sum()  # negative
    n_orders = sales.loc[~sales["Invoice"].str.startswith("C"), "Invoice"].nunique()
    n_customers = cust_df["CustomerIDStr"].nunique()
    aov = gross_revenue / n_orders

    findings.append(("Headline Metrics", f"""
- Net revenue (Dec 2009 - Dec 2011, after cancellations): **{money(total_revenue)}**
- Gross product sales (before cancellations): **{money(gross_revenue)}**
- Revenue reversed by cancellations: **{money(abs(cancelled_revenue))}** ({abs(cancelled_revenue)/gross_revenue*100:.1f}% of gross sales)
- Unique invoiced orders: **{n_orders:,}**
- Identifiable unique customers: **{n_customers:,}** (plus {(df['CustomerIDStr']=='GUEST').sum():,} guest-checkout line items with no customer ID)
- Average order value: **{money(aov)}**
"""))

    # =====================================================================
    # 2. MONTHLY REVENUE TREND (+ seasonality)
    # =====================================================================
    monthly = sales.groupby("InvoiceMonth")["Revenue"].sum().reset_index()
    monthly = monthly[monthly["InvoiceMonth"] < "2011-12"]  # drop partial final month (only 9 days of data)
    monthly["InvoiceMonth"] = pd.to_datetime(monthly["InvoiceMonth"])
    monthly.to_csv(ROOT / "data" / "cleaned" / "monthly_revenue.csv", index=False)

    monthly["MonthNum"] = monthly["InvoiceMonth"].dt.month
    nov_avg = monthly[monthly["MonthNum"] == 11]["Revenue"].mean()
    all_avg = monthly["Revenue"].mean()
    nov_lift = nov_avg / all_avg

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly["InvoiceMonth"], monthly["Revenue"], marker="o", linewidth=2, color="#2563eb")
    ax.fill_between(monthly["InvoiceMonth"], monthly["Revenue"], alpha=0.08, color="#2563eb")
    ax.set_title("Monthly Net Revenue - Online Retail II (Dec 2009 - Oct 2011)", fontsize=13, weight="bold")
    ax.set_ylabel("Revenue (£)")
    ax.set_xlabel("")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"£{x/1000:,.0f}k"))
    fig.autofmt_xdate()
    fig.savefig(VIZ / "01_monthly_revenue_trend.png")
    plt.close(fig)

    findings.append(("Seasonality", f"""
- November is the strongest month every year, averaging **{money(nov_avg)}**, a **{nov_lift:.2f}x** lift over the all-month average of {money(all_avg)} - a pre-Christmas ordering spike concentrated in a single month.
- Full year-over-year comparison is not possible since the data ends Dec 9, 2011 (partial month, excluded from trend chart).
"""))

    # =====================================================================
    # 3. CUSTOMER RFM SEGMENTATION
    # =====================================================================
    snapshot_date = cust_df["InvoiceDate"].max() + pd.Timedelta(days=1)
    rfm = cust_df.groupby("CustomerIDStr").agg(
        Recency=("InvoiceDate", lambda x: (snapshot_date - x.max()).days),
        Frequency=("Invoice", lambda x: x[~x.str.startswith("C")].nunique()),
        Monetary=("Revenue", "sum"),
    ).reset_index()
    rfm = rfm[rfm["Frequency"] > 0]  # drop customers whose only activity was a cancellation

    # Quantile-based 1-5 scores (5 = best). Recency is reversed (lower days = better).
    rfm["R_Score"] = pd.qcut(rfm["Recency"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M_Score"] = pd.qcut(rfm["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["RFM_Score"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]

    def segment(row):
        if row["RFM_Score"] >= 13:
            return "Champions"
        elif row["RFM_Score"] >= 10:
            return "Loyal"
        elif row["RFM_Score"] >= 7:
            return "At Risk"
        else:
            return "Hibernating/Lost"

    rfm["Segment"] = rfm.apply(segment, axis=1)
    rfm.to_csv(ROOT / "data" / "cleaned" / "customer_rfm.csv", index=False)

    seg_summary = rfm.groupby("Segment").agg(
        Customers=("CustomerIDStr", "count"),
        Revenue=("Monetary", "sum"),
        AvgRecencyDays=("Recency", "mean"),
    ).sort_values("Revenue", ascending=False)
    seg_summary["PctCustomers"] = seg_summary["Customers"] / seg_summary["Customers"].sum() * 100
    seg_summary["PctRevenue"] = seg_summary["Revenue"] / seg_summary["Revenue"].sum() * 100

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    order = seg_summary.index.tolist()
    colors = {"Champions": "#16a34a", "Loyal": "#2563eb", "At Risk": "#f59e0b", "Hibernating/Lost": "#dc2626"}
    bar_colors = [colors[s] for s in order]

    axes[0].bar(order, seg_summary["PctCustomers"], color=bar_colors)
    axes[0].set_title("Share of Customers by RFM Segment", weight="bold")
    axes[0].set_ylabel("% of customers")
    for i, v in enumerate(seg_summary["PctCustomers"]):
        axes[0].text(i, v + 0.5, f"{v:.1f}%", ha="center", fontsize=10)

    axes[1].bar(order, seg_summary["PctRevenue"], color=bar_colors)
    axes[1].set_title("Share of Revenue by RFM Segment", weight="bold")
    axes[1].set_ylabel("% of revenue")
    for i, v in enumerate(seg_summary["PctRevenue"]):
        axes[1].text(i, v + 0.5, f"{v:.1f}%", ha="center", fontsize=10)

    fig.suptitle("Customer Value Concentration (RFM Segmentation)", fontsize=14, weight="bold")
    fig.tight_layout()
    fig.savefig(VIZ / "02_rfm_segments.png")
    plt.close(fig)

    at_risk_revenue = seg_summary.loc["At Risk", "Revenue"] + seg_summary.loc["Hibernating/Lost", "Revenue"]
    at_risk_customers = seg_summary.loc["At Risk", "Customers"] + seg_summary.loc["Hibernating/Lost", "Customers"]
    champions_pct_rev = seg_summary.loc["Champions", "PctRevenue"]
    champions_pct_cust = seg_summary.loc["Champions", "PctCustomers"]

    findings.append(("Customer Concentration & Churn Risk (RFM)", f"""
- **Champions** are only **{champions_pct_cust:.1f}%** of the customer base but generate **{champions_pct_rev:.1f}%** of total revenue - a classic Pareto concentration, meaning retention programs targeted at a few hundred accounts protect a disproportionate share of revenue.
- **At Risk + Hibernating/Lost** customers ({at_risk_customers:,} people, {seg_summary.loc[['At Risk','Hibernating/Lost'],'PctCustomers'].sum():.1f}% of the base) represent **{money(at_risk_revenue)}** in historical revenue now going quiet (average recency: {seg_summary.loc['At Risk','AvgRecencyDays']:.0f}+ days since last order) - this is the size of the win-back / re-engagement opportunity.
- Segment thresholds: RFM score (Recency+Frequency+Monetary, each scored 1-5 by quintile) >=13 = Champions, 10-12 = Loyal, 7-9 = At Risk, <=6 = Hibernating/Lost.
"""))

    # RFM correlation heatmap (distributions/correlations requirement)
    fig, ax = plt.subplots(figsize=(6, 5))
    corr = rfm[["Recency", "Frequency", "Monetary"]].corr()
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=ax, square=True, cbar_kws={"shrink": 0.8})
    ax.set_title("Correlation: Recency vs Frequency vs Monetary Value", weight="bold")
    fig.savefig(VIZ / "03_rfm_correlation_heatmap.png")
    plt.close(fig)

    # =====================================================================
    # 4. ONE-AND-DONE CUSTOMERS
    # =====================================================================
    one_time = rfm[rfm["Frequency"] == 1]
    one_time_pct = len(one_time) / len(rfm) * 100
    one_time_revenue = one_time["Monetary"].sum()

    fig, ax = plt.subplots(figsize=(7.5, 5))
    freq_capped = rfm["Frequency"].clip(upper=15)
    sns.histplot(freq_capped, bins=15, ax=ax, color="#2563eb")
    ax.set_title("Distribution of Orders per Customer (capped at 15)", weight="bold")
    ax.set_xlabel("Number of distinct orders")
    ax.set_ylabel("Number of customers")
    fig.savefig(VIZ / "04_order_frequency_distribution.png")
    plt.close(fig)

    findings.append(("Repeat Purchase Behaviour", f"""
- **{one_time_pct:.1f}%** of identifiable customers ({len(one_time):,} people) have placed exactly **one** order in the ~2-year window, together worth **{money(one_time_revenue)}** in first-purchase revenue with no repeat business captured yet.
- Converting even 10% of one-time buyers into a second purchase at the average order value ({money(aov)}) would add roughly **{money(len(one_time)*0.10*aov)}** in incremental revenue.
"""))

    # =====================================================================
    # 5. COUNTRY ANALYSIS
    # =====================================================================
    country_sales = sales[sales["IsRealCountry"]].copy()
    country_rev = country_sales.groupby("Country").agg(
        Revenue=("Revenue", "sum"),
        Orders=("Invoice", "nunique"),
    ).sort_values("Revenue", ascending=False)
    country_rev["AOV"] = country_rev["Revenue"] / country_rev["Orders"]
    top10 = country_rev.head(10)

    uk_share = country_rev.loc["United Kingdom", "Revenue"] / country_rev["Revenue"].sum() * 100
    uk_aov = country_rev.loc["United Kingdom", "AOV"]
    intl_aov = country_rev.drop("United Kingdom")["Revenue"].sum() / country_rev.drop("United Kingdom")["Orders"].sum()

    fig, ax = plt.subplots(figsize=(9, 6))
    bars = ax.barh(top10.index[::-1], top10["Revenue"][::-1] / 1000, color="#2563eb")
    ax.set_title("Top 10 Countries by Revenue", weight="bold")
    ax.set_xlabel("Revenue (£ thousands)")
    fig.savefig(VIZ / "05_top10_countries_revenue.png")
    plt.close(fig)

    findings.append(("Geographic Concentration", f"""
- The **United Kingdom drives {uk_share:.1f}%** of total revenue - the business is highly domestically concentrated, and international demand (the remaining {100-uk_share:.1f}%) is spread thinly across 40+ countries.
- International orders have a **{intl_aov/uk_aov:.2f}x higher average order value** ({money(intl_aov)} vs {money(uk_aov)} for the UK), suggesting international customers behave more like bulk/wholesale buyers - an underexploited segment for a targeted export/wholesale push.
"""))

    # =====================================================================
    # 6. PRODUCT ANALYSIS (Pareto)
    # Exclude non-product administrative StockCodes (postage, manual
    # adjustments, carriage, samples, bank charges, Amazon channel fees) -
    # these are real revenue/cost lines but not "products" and would
    # otherwise pollute a product-performance ranking.
    # =====================================================================
    NON_PRODUCT_CODES = {"POST", "DOT", "M", "C2", "PADS", "BANK CHARGES", "CRUK", "AMAZONFEE", "S", "D"}
    product_sales = sales[~sales["StockCode"].str.upper().isin(NON_PRODUCT_CODES)]
    product_rev = product_sales.groupby("Description")["Revenue"].sum().sort_values(ascending=False)
    top10_products = product_rev.head(10)
    cum_pct = (product_rev.cumsum() / product_rev.sum() * 100)
    n_products = len(product_rev)
    n_for_80pct = (cum_pct <= 80).sum()
    pct_products_for_80pct_rev = n_for_80pct / n_products * 100

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top10_products.index[::-1], top10_products.values[::-1] / 1000, color="#16a34a")
    ax.set_title("Top 10 Products by Revenue", weight="bold")
    ax.set_xlabel("Revenue (£ thousands)")
    fig.tight_layout()
    fig.savefig(VIZ / "06_top10_products_revenue.png")
    plt.close(fig)

    findings.append(("Product Concentration", f"""
- Just **{pct_products_for_80pct_rev:.1f}%** of distinct products (about {n_for_80pct:,} of {n_products:,} SKUs) generate **80%** of total product revenue - a strong Pareto effect that should drive inventory and marketing prioritization toward a relatively small "core" catalog.
- Top single SKU: *{top10_products.index[0]}* at {money(top10_products.iloc[0])} in total revenue.
"""))

    # =====================================================================
    # 7. CANCELLATIONS / RETURNS
    # =====================================================================
    cancel_lines = df[df["IsCancelled"] & ~df["StockCode"].str.upper().isin(NON_PRODUCT_CODES)]
    cancel_by_product = cancel_lines.groupby("Description")["Revenue"].sum().sort_values().head(10)  # most negative
    cancel_rate_value = abs(cancelled_revenue) / gross_revenue * 100

    fig, ax = plt.subplots(figsize=(9, 6))
    vals = -cancel_by_product.values / 1000  # make positive for readability
    ax.barh(cancel_by_product.index[::-1], vals[::-1], color="#dc2626")
    ax.set_title("Top 10 Products by Cancelled Revenue (£ thousands)", weight="bold")
    ax.set_xlabel("Cancelled revenue (£ thousands)")
    fig.tight_layout()
    fig.savefig(VIZ / "07_top10_cancelled_products.png")
    plt.close(fig)

    findings.append(("Cancellations / Returns", f"""
- Cancellations wipe out **{cancel_rate_value:.1f}%** of gross product revenue ({money(abs(cancelled_revenue))}), concentrated in a small set of repeat SKUs - see `07_top10_cancelled_products.png` for the worst offenders, which are good candidates for a QA/listing-accuracy review.
"""))

    # =====================================================================
    # 8. COHORT RETENTION
    # =====================================================================
    cust_df["OrderMonth"] = cust_df["InvoiceDate"].dt.to_period("M")
    first_purchase = cust_df.groupby("CustomerIDStr")["OrderMonth"].min().rename("CohortMonth")
    cust_month = cust_df.join(first_purchase, on="CustomerIDStr")
    cust_month["CohortIndex"] = (
        (cust_month["OrderMonth"].dt.year - cust_month["CohortMonth"].dt.year) * 12
        + (cust_month["OrderMonth"].dt.month - cust_month["CohortMonth"].dt.month)
    )
    cohort_data = cust_month.groupby(["CohortMonth", "CohortIndex"])["CustomerIDStr"].nunique().reset_index()
    cohort_pivot = cohort_data.pivot(index="CohortMonth", columns="CohortIndex", values="CustomerIDStr")
    cohort_size = cohort_pivot.iloc[:, 0]
    retention = cohort_pivot.divide(cohort_size, axis=0) * 100
    retention = retention.iloc[:-1, :13]  # drop last partial cohort, cap at 12 months out

    month1_retention = retention[1].mean()

    fig, ax = plt.subplots(figsize=(12, 7))
    sns.heatmap(retention, annot=True, fmt=".0f", cmap="YlGnBu", ax=ax, cbar_kws={"label": "% of cohort still active"})
    ax.set_title("Monthly Cohort Retention (%)", weight="bold")
    ax.set_xlabel("Months since first purchase")
    ax.set_ylabel("Acquisition cohort (first purchase month)")
    fig.tight_layout()
    fig.savefig(VIZ / "08_cohort_retention_heatmap.png")
    plt.close(fig)

    findings.append(("Cohort Retention", f"""
- On average, only **{month1_retention:.1f}%** of a monthly acquisition cohort makes a second purchase in the very next month - retention drops off steeply right after the first order, which is exactly where a post-purchase email/loyalty nudge would have the most leverage.
"""))

    # =====================================================================
    # 9. ORDER VALUE DISTRIBUTION
    # =====================================================================
    order_value = sales[~sales["Invoice"].str.startswith("C")].groupby("Invoice")["Revenue"].sum()
    p99 = order_value.quantile(0.99)
    # Plot only orders below the 99th percentile so the tail of rare, very
    # large wholesale orders doesn't crush the x-axis - the true median/mean
    # (computed on the FULL, uncapped data) are still shown as reference lines.
    order_value_body = order_value[order_value <= p99]
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(order_value_body, bins=40, ax=ax, color="#7c3aed")
    ax.axvline(order_value.median(), color="black", linestyle="--", label=f"Median = {money(order_value.median())}")
    ax.axvline(order_value.mean(), color="red", linestyle="--", label=f"Mean = {money(order_value.mean())}")
    ax.set_title("Order Value Distribution (bottom 99% of orders shown)", weight="bold")
    ax.set_xlabel("Order value (£)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(VIZ / "09_order_value_distribution.png")
    plt.close(fig)

    findings.append(("Order Value Distribution", f"""
- Order values are heavily right-skewed: median order is **{money(order_value.median())}** but the mean is **{money(order_value.mean())}**, pulled up by a long tail of large wholesale-style orders - median, not mean, is the right metric for typical customer behaviour.
"""))

    # write findings file
    out_md = ["# Business Findings (Generated From Data)\n"]
    for title, text in findings:
        out_md.append(f"## {title}\n{text}")
    (ROOT / "data" / "cleaned" / "business_findings.md").write_text("\n".join(out_md))

    print("\n\nAll charts and findings written successfully.")
    print("Findings summary:")
    print("\n".join(out_md))


if __name__ == "__main__":
    main()
