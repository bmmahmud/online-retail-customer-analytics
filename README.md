# Online Retail Customer Analytics: RFM Segmentation, Cohort Retention & Revenue Insights

![Python](https://img.shields.io/badge/Python-3.10-blue?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.3-150458?logo=pandas&logoColor=white)
![Status](https://img.shields.io/badge/Status-Complete-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

An end-to-end data analytics project on **1.03M+ real transaction records** from a UK-based online retailer, covering data cleaning, exploratory analysis, RFM customer segmentation, cohort retention, and quantified business recommendations.

## Table of Contents

- [Problem Statement](#problem-statement)
- [Dataset](#dataset)
- [Methodology](#methodology)
- [Key Findings](#key-findings)
- [Visualizations](#visualizations)
- [Business Recommendations](#business-recommendations)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Getting the Full Data](#getting-the-full-data)
- [License](#license)

## Problem Statement

Retailers with a large, anonymous, high-churn customer base often can't answer three basic questions: **who are our most valuable customers, how many of them are we quietly losing, and where is revenue concentrated enough to protect first?** This project answers those questions for a real two-year UK e-commerce transaction log by cleaning the raw export, building a customer-level RFM (Recency/Frequency/Monetary) segmentation, and translating the output into specific, dollar-quantified retention and growth recommendations.

## Dataset

**Source:** [Online Retail II — UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

All transactions for a UK-based, non-store online retailer specializing in unique all-occasion gifts, covering **December 1, 2009 – December 9, 2011**. Each row is one product line item on an invoice.

| Column | Description |
|---|---|
| `Invoice` | Invoice number (prefixed `C` = cancellation) |
| `StockCode` | Product/item code |
| `Description` | Product name |
| `Quantity` | Units per line item |
| `InvoiceDate` | Date/time of the transaction |
| `Price` | Unit price (£) |
| `CustomerID` | Customer identifier (missing for guest checkouts) |
| `Country` | Customer's country |

**Raw size:** 1,067,371 rows / 8 columns / ~93 MB. Only a 2,000-row sample is committed to this repo — see [Getting the Full Data](#getting-the-full-data) to reproduce the complete pipeline locally.

## Methodology

### 1. Data Cleaning (`src/01_data_cleaning.py`)

Every decision below was made after profiling the raw file, not guessed - see in-code comments for the full rationale:

| # | Issue found | Decision | Rows affected |
|---|---|---|---|
| 1 | Exact duplicate rows | Dropped (keep first) | 34,335 |
| 2 | `StockCode == 'B'` accounting write-offs ("Adjust bad debt", up to -£53,594) | Removed - not product sales | 6 |
| 3 | Missing `Description` | Backfilled via StockCode lookup; unresolved rows labeled `UNKNOWN PRODUCT` | 4,382 |
| 4 | £0-price operational rows (damages, samples, "lost", stock corrections) | Removed from sales analysis; unit count logged separately | 6,014 |
| 5 | Cancelled orders (`Invoice` starts with `C`) | **Kept**, flagged `IsCancelled` (already negative revenue, nets out automatically) | 19,104 flagged |
| 6 | `CustomerID` missing (guest checkout) | Kept for revenue totals, excluded from customer-level RFM, labeled `GUEST` | 229,201 (22.3%) |
| 7 | Extreme `Quantity`/`Price` outliers (e.g. a single 80,995-unit order) | **Flagged, not deleted** - traced to repeat, identifiable wholesale customers, i.e. a real segment, not data errors | 41,365 flagged |
| 8 | Non-product administrative StockCodes (`POST`, `DOT`, `M`, `D`, `C2`, `BANK CHARGES`, `AMAZONFEE`, `CRUK`, `S`) | Excluded from product-level rankings only (postage/manual/discount lines aren't "products") | — |

Net result: **1,027,016 clean rows retained (96.2% of raw data)**, with every removal justified and logged to `data/cleaned/cleaning_report.txt`.

### 2. Exploratory Analysis & Insight Generation (`src/02_eda_and_insights.py`)

- Monthly revenue trend & seasonality
- Customer-level RFM scoring (quintile-based, 1-5 per dimension) and segmentation into Champions / Loyal / At Risk / Hibernating-Lost
- Recency-Frequency-Monetary correlation analysis
- Order-frequency and order-value distributions
- Country- and product-level revenue concentration (Pareto analysis)
- Cancellation/return impact by product
- Monthly acquisition-cohort retention analysis

## Key Findings

**1. Revenue is dangerously concentrated in a small customer base.** Champions are only **22.1% of customers** but generate **74.1% of all revenue**. Meanwhile, **At Risk + Hibernating/Lost customers (54.8% of the base, 3,219 people)** represent **£1,624,861** in historical revenue that has gone quiet (200+ days average since last order) - the single largest win-back opportunity in the business.

**2. Retention breaks down immediately after the first purchase.** Only **25.0%** of a typical monthly acquisition cohort returns for a second purchase the very next month, and **27.6% of customers (1,623 people, worth £517,236 in first-purchase revenue)** never come back at all. Converting just 10% of one-time buyers into repeat customers would add an estimated **£82,880** in incremental revenue.

**3. The business is over-concentrated in one country and under-monetizing international demand.** The UK drives **85.1%** of revenue, but international orders carry a **1.82x higher average order value** (£869 vs £476) - the smaller international base is quietly outspending domestic customers per order, pointing to an under-invested export/wholesale channel.

**4. Cancellations are a real, trackable revenue leak.** Order cancellations reverse **7.1% of gross product revenue (£1,462,051)**, concentrated in a handful of repeat SKUs (see `07_top10_cancelled_products.png`) - a short list a QA/listing-accuracy review could target directly. Separately, just **22.0% of SKUs (~1,175 of 5,347) generate 80% of product revenue**, meaning inventory and marketing attention is easy to prioritize onto a well-defined core catalog.

Full findings with methodology notes: [`data/cleaned/business_findings.md`](data/cleaned/business_findings.md)

## Visualizations

| Chart | Insight |
|---|---|
| ![Monthly Revenue Trend](visualizations/01_monthly_revenue_trend.png) | Revenue climbs sharply into November every year (1.80x the all-month average) before the holiday season, then resets in January. |
| ![RFM Segments](visualizations/02_rfm_segments.png) | 22.1% of customers (Champions) drive 74.1% of revenue - textbook Pareto concentration. |
| ![RFM Correlation](visualizations/03_rfm_correlation_heatmap.png) | Frequency and Monetary value are strongly correlated (0.63); Recency is inversely related to both. |
| ![Order Frequency Distribution](visualizations/04_order_frequency_distribution.png) | The single largest customer group by far is one-time buyers. |
| ![Top 10 Countries](visualizations/05_top10_countries_revenue.png) | The UK dwarfs every other market; the next 9 countries combined are a fraction of UK revenue. |
| ![Top 10 Products](visualizations/06_top10_products_revenue.png) | A small set of gift/decor SKUs (e.g. Regency Cakestand, White Hanging Heart T-Light Holder) anchor total product revenue. |
| ![Top 10 Cancelled Products](visualizations/07_top10_cancelled_products.png) | Cancellation value is concentrated in a short list of SKUs worth investigating for quality/listing issues. |
| ![Cohort Retention Heatmap](visualizations/08_cohort_retention_heatmap.png) | Retention decays fast after month 1 for nearly every acquisition cohort, with no cohort recovering back above ~40%. |
| ![Order Value Distribution](visualizations/09_order_value_distribution.png) | Order values are right-skewed - median (£302) is a more representative "typical order" than the mean (£511). |

## Business Recommendations

1. **Launch a win-back campaign for At Risk/Hibernating customers** (3,219 people, £1.6M in historical revenue) before they fully lapse - even a modest reactivation rate outperforms new-customer acquisition on cost.
2. **Build a post-first-purchase retention flow** (email/loyalty nudge in the first 30 days) targeting the 27.6% one-time-buyer segment - this is the highest-leverage point in the funnel given month-1 retention is only 25%.
3. **Protect the Champions segment explicitly** (22.1% of customers, 74.1% of revenue) with a dedicated VIP/loyalty tier - losing even a small fraction of this group has an outsized revenue impact.
4. **Investigate a targeted international/wholesale channel** - non-UK orders already carry an 82% higher AOV; formalizing bulk/export pricing could capture demand currently served ad hoc.
5. **Run a QA review on the top cancelled SKUs** to cut into the £1.46M in reversed revenue, and prioritize inventory/marketing spend on the ~22% of SKUs that already generate 80% of product revenue.

## Project Structure

```
online-retail-customer-analytics/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── src/
│   ├── 01_data_cleaning.py          # Load raw data, apply & document every cleaning decision
│   └── 02_eda_and_insights.py       # EDA, RFM segmentation, charts, quantified findings
├── data/
│   ├── raw/
│   │   └── online_retail_II_sample.csv        # 2,000-row sample (full data: see below)
│   └── cleaned/
│       ├── online_retail_cleaned_sample.csv   # 2,000-row sample of the cleaned output
│       ├── cleaning_report.txt                # Full log from the cleaning run
│       ├── customer_rfm.csv                   # Customer-level RFM scores + segment
│       ├── monthly_revenue.csv                # Monthly revenue series
│       └── business_findings.md               # All quantified findings, generated from data
└── visualizations/
    ├── 01_monthly_revenue_trend.png
    ├── 02_rfm_segments.png
    ├── 03_rfm_correlation_heatmap.png
    ├── 04_order_frequency_distribution.png
    ├── 05_top10_countries_revenue.png
    ├── 06_top10_products_revenue.png
    ├── 07_top10_cancelled_products.png
    ├── 08_cohort_retention_heatmap.png
    └── 09_order_value_distribution.png
```

## Tech Stack

- **Python 3.10**
- **pandas** / **numpy** - data cleaning and aggregation
- **matplotlib** / **seaborn** - visualization
- **scipy** - statistical utilities

## Getting Started

```bash
# 1. Clone the repo
git clone https://github.com/bmmahmud/online-retail-customer-analytics.git
cd online-retail-customer-analytics

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Get the full dataset - see "Getting the Full Data" below.
#    The repo ships with a 2,000-row sample so the scripts run out of the box.

# 4. Run the pipeline
python3 src/01_data_cleaning.py
python3 src/02_eda_and_insights.py
```

Running both scripts regenerates `data/cleaned/*` and every chart in `visualizations/` from scratch.

## Getting the Full Data

To keep this repository lightweight, only a 2,000-row sample of the raw and cleaned data is committed. To reproduce the analysis on the **full 1.03M-row dataset**:

1. Download `online_retail_II.xlsx` from the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (or the equivalent CSV mirror on [Kaggle](https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci)).
2. Convert/save it as `data/raw/online_retail_II.csv` (columns: `Invoice, StockCode, Description, Quantity, InvoiceDate, Price, CustomerID, Country`).
3. Run `python3 src/01_data_cleaning.py` followed by `python3 src/02_eda_and_insights.py`.

All figures and findings in this README were generated from the full dataset.

## License

Released under the [MIT License](LICENSE).

---

Built by [Ashik Mahmud](https://github.com/bmmahmud)
