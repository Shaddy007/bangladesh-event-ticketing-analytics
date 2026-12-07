# Project Charter

## 1. Project Information

| Attribute | Details |
|---|---|
| Project Name | Bangladesh Event Ticketing: Price, Trust & Market Intelligence |
| Project Type | Independent Data Analytics Portfolio Project |
| Industry | Digital Event Ticketing |
| Market | Bangladesh |
| Target Audience | Business Stakeholders, Product Managers and Data Analysts |
| Event Research Period | 2023-2026 |
| Incident Research Period | 2022-2026 |
| Currency | BDT |
| Technology Stack | Python, PostgreSQL, Excel, Power BI |
| Project Status | In Development |

## 2. Business Background

Digital event ticketing platforms enable event organizers to distribute
tickets and customers to discover and purchase event passes.

This project investigates publicly observable pricing strategies,
platform capabilities, customer experiences and reported trust-related
incidents within Bangladesh's digital event ticketing ecosystem.

The analysis is designed to support evidence-based business decisions
for a hypothetical new entrant or an existing ticketing platform
seeking to improve its product offering.

## 3. Business Problem

A prospective event ticketing business needs reliable market intelligence
to understand competitor positioning, advertised ticket prices,
customer pain points and potential product differentiation opportunities.

Public information is distributed across event listings, official
platform policies, app reviews and published news reports.

Without consolidating and validating these sources, business decisions
may rely on incomplete information or unsupported assumptions.

## 4. Primary Objective

Develop a reproducible analytics solution that converts verified
publicly available ticketing data into actionable pricing, customer
trust, competitive intelligence and product strategy recommendations.

## 5. Specific Objectives

- Analyze advertised ticket prices across event categories and platforms.
- Compare ticket tier structures and pricing distributions.
- Identify geographic and temporal patterns in observed event listings.
- Evaluate documented platform features and payment capabilities.
- Analyze publicly reported customer trust and ticketing incidents.
- Identify recurring complaints in authentic application reviews.
- Investigate relationships between review ratings and complaint themes.
- Identify evidence-supported product improvement opportunities.
- Develop an interactive Power BI decision-support dashboard.
- Present actionable business and product recommendations.

## 6. Stakeholders

The following stakeholders represent hypothetical business users
of the analytical solution.

| Stakeholder | Information Needs |
|---|---|
| Business Leadership | Market observations and strategic opportunities |
| Product Manager | Customer pain points and feature priorities |
| Pricing Manager | Ticket price distributions and tier strategies |
| Operations Manager | Ticketing disruptions and operational risks |
| Customer Experience Team | Review themes and service complaints |
| Risk and Compliance Team | Publicly reported trust and security concerns |
| Marketing Team | Observed event category and geographic patterns |

## 7. Key Business Questions

### Market Intelligence

- BQ-01: Which platforms have the most event listings in the collected sample?
- BQ-02: Which event categories are most frequently observed?
- BQ-03: How are observed events distributed geographically?
- BQ-04: How does observed event activity vary over time?

### Pricing Intelligence

- BQ-05: What are the median and mean advertised ticket prices?
- BQ-06: How do ticket prices vary across event categories?
- BQ-07: How do comparable ticket tiers differ across platforms?
- BQ-08: What are the observed differences between general and premium tiers?
- BQ-09: What early-bird and student discounts are explicitly documented?
- BQ-10: How do pricing distributions differ between comparable event groups?

### Customer Trust

- BQ-11: What types of ticketing incidents are publicly reported?
- BQ-12: How are reported incidents distributed across time and issue types?
- BQ-13: What recurring customer complaints appear in application reviews?
- BQ-14: Which complaint themes are associated with lower review ratings?
- BQ-15: What refund, payment and admission-related concerns are documented?

### Competitive Intelligence

- BQ-16: Which standardized features are confirmed by platform documentation?
- BQ-17: Which features remain unverified?
- BQ-18: How do documented payment and ticket management capabilities differ?
- BQ-19: What customer needs are not clearly addressed by existing offerings?

### Product Strategy

- BQ-20: Which product improvements are supported by the collected evidence?
- BQ-21: Which features should be considered for an initial product release?
- BQ-22: What pricing and trust-related recommendations can be justified?
- BQ-23: What additional information is required before making market-wide decisions?

## 8. Project Scope

### In Scope

- Publicly listed Bangladesh-based events.
- Published ticket tier names and prices.
- Official platform features and policies.
- Publicly available application reviews.
- Published ticketing-related news incidents.
- Data collection and source verification.
- Data cleaning, transformation and validation.
- Relational database design.
- SQL-based business analysis.
- Exploratory and statistical analysis.
- Power BI dashboard development.
- Business and product recommendations.

### Out of Scope

- Estimated ticket sales or transaction volumes.
- Estimated platform revenue or profitability.
- Unsupported market share calculations.
- Private customer or organizer records.
- Unauthorized access to platform systems.
- Synthetic events, prices, reviews or incidents.
- Unverified security vulnerability claims.
- Production ticketing platform development.
- Claims of causal relationships without appropriate evidence.

## 9. Planned Data Sources

| Dataset | Proposed Source |
|---|---|
| Platforms | Official platform websites |
| Events | Official event listing pages |
| Ticket Tiers | Published ticket pricing information |
| Platform Features | Official documentation and policies |
| Trust Incidents | Reputable published news reports |
| Customer Reviews | Public application store reviews |

All sources must be verified before their records are accepted into
the analytical dataset.

## 10. Research Targets

| Dataset | Target Records |
|---|---:|
| Platforms | 5 or more |
| Events | 150 or more |
| Ticket Tiers | 300 or more |
| Trust Incidents | 30 or more |
| Platform Features | 60 or more |
| Customer Reviews | 1000 or more |

These figures are research targets, not verified record counts or
mandatory quotas. Actual dataset sizes will depend on the availability
and quality of legitimate source data.

## 11. Success Criteria

- Every retained factual record has traceable source evidence.
- No fabricated observations are included.
- Primary keys are unique and non-null.
- Foreign-key relationships pass validation.
- Ticket prices are numeric, non-negative and recorded in BDT.
- Missing and unknown values are handled transparently.
- Personal information is excluded from published datasets.
- Data transformations are documented and reproducible.
- Statistical methods are appropriate for the available sample.
- Dashboard metrics reconcile with validated source data.
- Business recommendations are traceable to analytical findings.
- Project limitations are clearly documented.

## 12. Research Limitations

Public event listings may not represent the complete ticketing market.

Advertised ticket prices do not establish actual ticket sales,
transaction revenue or customer willingness to pay.

Application reviews are self-selected observations and may not
represent the entire customer population.

Published incident counts are not equivalent to platform failure rates.

Missing feature documentation does not prove feature unavailability.

Statistical findings must be interpreted in the context of sampling,
coverage limitations, missing information and potential confounding.

## 13. Expected Deliverables

- Verified and privacy-safe analytical datasets
- Data source register
- Data dictionary
- Data quality validation report
- Reproducible Python data pipelines
- PostgreSQL relational database
- SQL business analysis scripts
- Exploratory and statistical analysis notebooks
- Excel data audit workbook
- Interactive Power BI dashboard
- Competitive feature analysis
- Customer experience analysis
- Product prioritization matrix
- Executive recommendation report
- Professional GitHub repository

## 14. Ethical and Analytical Principles

- Evidence before conclusions.
- Accuracy before dataset size.
- Transparency before presentation.
- Reproducibility before complexity.
- Customer privacy before data collection.
- Business relevance before unnecessary metrics.
