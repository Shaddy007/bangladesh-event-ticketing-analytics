# Bangladesh Event Ticketing: Price, Trust & Market Intelligence

An independent analytics and product strategy portfolio case study exploring publicly listed event prices, ticketing-related trust incidents and documented competitor capabilities in Bangladesh. The project connects data engineering, descriptive analysis, business analysis and proposed product requirements.

## Executive overview

![Executive Overview — Power BI](powerbi/screenshots/01-executive-overview.png)

| Metric | Result |
|---|---:|
| Observed event listings | 82 |
| Platforms represented | 5 |
| Published ticket and registration offerings | 106 |
| Priced event listings | 49 (59.76%) |
| Median listed offering price | BDT 500.00 |
| Mean listed offering price | BDT 1,635.81 |
| Listed price IQR | BDT 1,058.00 |
| Reported incident records | 23 |
| Documented feature assessments | 28 of 60 (46.67%) |
| Source traceability rate | 100% |

Evidence cut: 7 December 2026. Listings are platform-specific observations, not unique completed events. Prices are published offers of mixed scope, not transactions. Incident records include allegations and do not measure platform reliability. Source traceability measures linkage, not factual accuracy.

## Business questions

- How are collected listings distributed across platforms, event categories, cities and time?
- How do listed prices, offering types and documented fees vary within the sample?
- Which reported trust issues and competitor evidence gaps warrant further investigation?
- Which product capabilities should be investigated and prioritized before a pilot?

## Data and methodology

The processed snapshot covers Quicket, Tickify, Ticket Tomorrow, Tickyto and Shohoz. It contains 139 source records, 1,368 field-level evidence rows, 82 listings, 106 offerings, 23 incident records and 60 feature assessments. Source records and field evidence are maintained separately from the analytical entities. No eligible app reviews were collected; review metrics are N/A.

1. Collect public records and retain source references and uncertainty flags.
2. Clean and validate CSVs; load the relational model into PostgreSQL.
3. Analyze with SQL and Python; reconcile the KPI scorecard across analytical outputs.
4. Build Excel and Power BI reports with explicit denominator and filter scope.
5. Translate descriptive findings into testable product hypotheses and proposed acceptance criteria.

**Tooling:** Python (pandas, NumPy, SciPy, Matplotlib), PostgreSQL, SQL, Excel, Power BI (Power Query, DAX), Git and GitHub.

## Findings and decisions

- Dhaka contributes 68 of 82 collected listings; this is sample concentration, not a national demand estimate.
- 33 listings lack recorded prices. Seventeen offerings have documented separate fees; missing fees are not zero.
- Cancellation/postponement (7), gatecrashing/security (5) and refund dispute (4) are the three largest issue categories within 23 collected incident records.
- Of 60 feature assessments, 28 are documented Y and 32 are Unknown; none are documented N. Unknown does not establish feature absence.
- Proposed first release: event-change communication, refund tracking, secure admission, access control and transparent pricing. Validate with stakeholder research and operational testing before implementation.

## Deliverables

| Area | Location |
|---|---|
| Planning, requirements and research | `docs/` |
| Cleaned snapshot and source lineage | `data/processed/` |
| Collection, ETL and validation | `scripts/` |
| PostgreSQL schema and analytical SQL | `sql/` |
| Exploratory notebook | `notebooks/01_event_ticketing_eda.ipynb` |
| SQL KPI scorecard | [reports/sql-analysis/kpi_scorecard.csv](reports/sql-analysis/kpi_scorecard.csv) |
| Python outputs | `reports/python-analysis/` |
| Excel analytical workbook | [Bangladesh-Event-Ticketing-Analysis.xlsx](excel/Bangladesh-Event-Ticketing-Analysis.xlsx) |
| Power BI report | `powerbi/Bangladesh-Event-Ticketing-Intelligence.pbix` |
| Market intelligence | [Market Intelligence Report](reports/Market-Intelligence-Report.md) |
| Product requirements | [Product Requirements Document](docs/product/Product-Requirements-Document.md) |
| Prioritization, stories, roadmap and metrics | `excel/` |
| Final analytical report | [Final Analytical Report](reports/Bangladesh-Event-Ticketing-Intelligence-Report.pdf) |

### Power BI pages

Executive Overview · Ticket Pricing Intelligence · Competitive Landscape · Customer Trust & Risk · Product Opportunities. Event-year and category filters apply to event-related visuals, not incident records. Source evidence tables are independent of event filters.

## Reproduce and review

Use Python 3, PostgreSQL, Excel and Power BI Desktop on Windows. From the repository root, create a virtual environment and install the pinned dependencies in `requirements.txt`. Configure local database credentials using the project's environment configuration; never commit credentials. Review the ETL and analysis scripts before execution. A local database is needed for SQL runs; Power BI's imported snapshot and the Excel workbook can be reviewed separately.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/validation/audit_portfolio.py
```

The final audit checks expected files, snapshot counts, selected KPIs and obvious tracked-file exclusions. It does not execute Power BI, PostgreSQL, source websites or a comprehensive security scan. See `reports/portfolio-audit.json` after running it locally.

## Limitations

The sample is non-random and incomplete. Four event records retain review flags; two concern platform attribution. Eleven incidents lack dates and twenty lack a registered platform mapping. The dataset is not a market census and does not establish revenue, sales, market share, causal effects or platform failure rates. Source snapshots and full independent verification are incomplete. Product priorities, stories, release sequence and success metrics are proposed, not customer-validated; no commercial baselines or targets are claimed.
