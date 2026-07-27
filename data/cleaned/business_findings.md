# Business Findings (Generated From Data)

## Headline Metrics

- Net revenue (Dec 2009 - Dec 2011, after cancellations): **£19,003,148**
- Gross product sales (before cancellations): **£20,465,198**
- Revenue reversed by cancellations: **£1,462,051** (7.1% of gross sales)
- Unique invoiced orders: **40,076**
- Identifiable unique customers: **5,939** (plus 229,201 guest-checkout line items with no customer ID)
- Average order value: **£511**

## Seasonality

- November is the strongest month every year, averaging **£1,484,080**, a **1.80x** lift over the all-month average of £826,141 - a pre-Christmas ordering spike concentrated in a single month.
- Full year-over-year comparison is not possible since the data ends Dec 9, 2011 (partial month, excluded from trend chart).

## Customer Concentration & Churn Risk (RFM)

- **Champions** are only **22.1%** of the customer base but generate **74.1%** of total revenue - a classic Pareto concentration, meaning retention programs targeted at a few hundred accounts protect a disproportionate share of revenue.
- **At Risk + Hibernating/Lost** customers (3,219 people, 54.8% of the base) represent **£1,624,861** in historical revenue now going quiet (average recency: 196+ days since last order) - this is the size of the win-back / re-engagement opportunity.
- Segment thresholds: RFM score (Recency+Frequency+Monetary, each scored 1-5 by quintile) >=13 = Champions, 10-12 = Loyal, 7-9 = At Risk, <=6 = Hibernating/Lost.

## Repeat Purchase Behaviour

- **27.6%** of identifiable customers (1,623 people) have placed exactly **one** order in the ~2-year window, together worth **£517,236** in first-purchase revenue with no repeat business captured yet.
- Converting even 10% of one-time buyers into a second purchase at the average order value (£511) would add roughly **£82,880** in incremental revenue.

## Geographic Concentration

- The **United Kingdom drives 85.1%** of total revenue - the business is highly domestically concentrated, and international demand (the remaining 14.9%) is spread thinly across 40+ countries.
- International orders have a **1.82x higher average order value** (£869 vs £476 for the UK), suggesting international customers behave more like bulk/wholesale buyers - an underexploited segment for a targeted export/wholesale push.

## Product Concentration

- Just **22.0%** of distinct products (about 1,175 of 5,347 SKUs) generate **80%** of total product revenue - a strong Pareto effect that should drive inventory and marketing prioritization toward a relatively small "core" catalog.
- Top single SKU: *REGENCY CAKESTAND 3 TIER* at £330,590 in total revenue.

## Cancellations / Returns

- Cancellations wipe out **7.1%** of gross product revenue (£1,462,051), concentrated in a small set of repeat SKUs - see `07_top10_cancelled_products.png` for the worst offenders, which are good candidates for a QA/listing-accuracy review.

## Cohort Retention

- On average, only **25.0%** of a monthly acquisition cohort makes a second purchase in the very next month - retention drops off steeply right after the first order, which is exactly where a post-purchase email/loyalty nudge would have the most leverage.

## Order Value Distribution

- Order values are heavily right-skewed: median order is **£302** but the mean is **£511**, pulled up by a long tail of large wholesale-style orders - median, not mean, is the right metric for typical customer behaviour.
