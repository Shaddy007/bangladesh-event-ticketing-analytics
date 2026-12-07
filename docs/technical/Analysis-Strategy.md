# Analysis Strategy

## 1. Overview

Project: Bangladesh Event Ticketing: Price, Trust & Market Intelligence

Status: Proposed analytical plan

The analysis will transform verified public observations into
pricing intelligence, competitive intelligence, customer experience
insights and evidence-based product recommendations.

All analytical methods remain conditional on the quality,
coverage and characteristics of the collected datasets.

## 2. Analytical Objectives

- Describe observed event listing patterns.
- Understand advertised ticket pricing distributions.
- Compare documented platform capabilities.
- Investigate publicly reported ticketing trust incidents.
- Analyze relevant customer reviews and complaint themes.
- Identify defensible business and product opportunities.

## 3. Analytical Layers

| Layer | Tool | Responsibility |
|---|---|---|
| Collection | Python | Collect permitted public observations |
| Validation | Python and pytest | Detect structural and quality issues |
| Storage | PostgreSQL | Maintain validated relational datasets |
| Exploration | Jupyter and Python | Profile distributions and investigate patterns |
| Business Analysis | PostgreSQL | Answer structured business questions |
| Statistical Analysis | SciPy and statsmodels | Evaluate eligible comparisons |
| Data Audit | Excel | Independently inspect and reconcile selected metrics |
| Visualization | Power BI | Communicate interactive analytical findings |
| Decision Support | Business Reports | Translate findings into recommendations |

## 4. Business Question Mapping

| ID | Business Question | Primary Method | Planned Visual |
|---|---|---|---|
| BQ-01 | Observed listings by platform | COUNT DISTINCT and ranking | Horizontal bar chart |
| BQ-02 | Observed event categories | Frequency distribution | Bar chart |
| BQ-03 | Geographic event distribution | Geographic aggregation | Map or bar chart |
| BQ-04 | Temporal event patterns | Monthly aggregation | Line chart |
| BQ-05 | Mean and median listed prices | AVG and PERCENTILE_CONT | KPI cards |
| BQ-06 | Prices across event categories | Quartiles and distribution analysis | Box plot |
| BQ-07 | Comparable ticket tiers across platforms | Stratified comparison | Grouped bar chart |
| BQ-08 | General and premium tier differences | Within-event paired comparison | Dot plot |
| BQ-09 | Documented early-bird and student discounts | Within-event price comparison | Bar chart |
| BQ-10 | Price distribution differences | Eligible statistical comparisons | Distribution plot |
| BQ-11 | Reported ticketing incident types | Frequency analysis | Horizontal bar chart |
| BQ-12 | Incident trends and severity | Date and severity aggregation | Stacked column chart |
| BQ-13 | Recurring customer complaints | Multi-label theme analysis | Ranked bar chart |
| BQ-14 | Complaint themes and low ratings | Contingency analysis | Heatmap |
| BQ-15 | Refund and payment concerns | Thematic and incident analysis | Matrix |
| BQ-16 | Confirmed platform capabilities | Conditional aggregation | Feature matrix |
| BQ-17 | Unverified platform capabilities | Evidence completeness analysis | Stacked bar chart |
| BQ-18 | Payment and ticket management differences | Competitive comparison | Feature matrix |
| BQ-19 | Potential unmet customer needs | Evidence triangulation | Opportunity matrix |
| BQ-20 | Evidence-supported improvements | Findings-to-action mapping | Recommendation table |
| BQ-21 | Initial product feature priorities | Transparent prioritization framework | Impact-effort matrix |
| BQ-22 | Pricing and trust recommendations | Combined analytical interpretation | Executive summary |
| BQ-23 | Remaining information needs | Research gap assessment | Coverage matrix |

## 5. SQL Analysis Plan

### Market Intelligence

| Query ID | Analytical Question | SQL Technique |
|---|---|---|
| SQL-001 | How many validated event listings exist? | COUNT DISTINCT |
| SQL-002 | Which platforms have the most observed listings? | GROUP BY and DENSE_RANK |
| SQL-003 | Which event categories occur most frequently? | Aggregation and percentage calculation |
| SQL-004 | How are listings distributed geographically? | GROUP BY |
| SQL-005 | How do monthly listing counts vary? | DATE_TRUNC and aggregation |
| SQL-006 | What are the observed monthly changes? | LAG and NULLIF |
| SQL-007 | Which platform-category combinations are most observed? | Partitioned ranking |
| SQL-008 | What proportion of events have verified prices? | LEFT JOIN and conditional aggregation |

### Pricing Intelligence

| Query ID | Analytical Question | SQL Technique |
|---|---|---|
| SQL-009 | What are the overall listed price statistics? | Aggregate functions |
| SQL-010 | What are the price quartiles and median? | PERCENTILE_CONT |
| SQL-011 | How do listed prices differ by category? | Grouped percentiles |
| SQL-012 | How do comparable prices differ across platforms? | CTE and stratified aggregation |
| SQL-013 | What is the observed ticket tier distribution? | Conditional aggregation |
| SQL-014 | Which events offer the widest price ranges? | MIN, MAX and ranking |
| SQL-015 | What are the minimum listed admission prices? | Grouped minimum |
| SQL-016 | What documented early-bird discounts exist? | Within-event joins |
| SQL-017 | What documented student discounts exist? | Within-event joins |
| SQL-018 | How do comparable general and premium prices differ? | Conditional aggregation |
| SQL-019 | Which prices fall outside group-specific IQR fences? | CTE and percentile calculation |
| SQL-020 | How does event-level pricing differ from tier-level pricing? | Multi-stage aggregation |

### Trust and Customer Experience

| Query ID | Analytical Question | SQL Technique |
|---|---|---|
| SQL-021 | How are reported incidents distributed by issue type? | GROUP BY |
| SQL-022 | How are incidents distributed by severity? | Conditional aggregation |
| SQL-023 | How do reported incident counts vary over time? | DATE_TRUNC |
| SQL-024 | What proportion of incidents have known platform attribution? | Conditional aggregation |
| SQL-025 | What are the observed review rating distributions? | GROUP BY |
| SQL-026 | What proportion of reviews have low ratings? | FILTER and NULLIF |
| SQL-027 | Which complaint themes occur most frequently? | Bridge-table joins |
| SQL-028 | How do low-rating shares vary by complaint theme? | CTE and conditional aggregation |
| SQL-029 | Which review themes frequently appear together? | Self-join |
| SQL-030 | How do observed review ratings vary over time? | Monthly aggregation |

### Competitive Intelligence

| Query ID | Analytical Question | SQL Technique |
|---|---|---|
| SQL-031 | Which platform features are documented? | Conditional aggregation |
| SQL-032 | What is each platform's evidence completeness? | FILTER and percentage calculation |
| SQL-033 | Which capabilities are confirmed across multiple platforms? | GROUP BY |
| SQL-034 | Which features remain unverified? | Filtering and aggregation |
| SQL-035 | How do payment capabilities compare? | Conditional aggregation |
| SQL-036 | Which capabilities are conditional or platform-wide? | Grouped comparison |

### Data Quality and Reconciliation

| Query ID | Analytical Question | SQL Technique |
|---|---|---|
| SQL-037 | Are there orphan foreign keys? | Anti-join |
| SQL-038 | Are there potentially duplicated observations? | GROUP BY and HAVING |
| SQL-039 | What is the source evidence coverage? | EXISTS and grouped aggregation |
| SQL-040 | Do analytical dataset counts reconcile? | Aggregate reconciliation |

These queries represent the planned analytical backlog.
Queries that cannot be supported by collected data will be
documented as deferred rather than executed using invented data.

## 6. Metric Grain and Join Rules

- Market metrics use the event listing grain.
- Ticket price metrics use the ticket offering grain unless stated otherwise.
- Event-level price summaries use one observation per eligible event.
- Incident metrics use distinct incident identifiers.
- Review metrics use distinct relevant review identifiers.
- Complaint frequencies use distinct review-theme associations.
- Feature metrics use the platform-feature assessment grain.

Do not join independent fact tables directly by platform_id.

Use dimensions, pre-aggregated views or separate analytical
queries to prevent fan-out and duplicated metrics.

## 7. Pricing Analysis Framework

### Primary Measures

- Minimum listed price
- Maximum listed price
- Mean listed price
- Median listed price
- First quartile
- Third quartile
- Interquartile range
- Median absolute deviation
- Number of eligible observations
- Pricing coverage

### Price Comparison Rules

- Distinguish paid tickets from free admission.
- Report free offerings separately where appropriate.
- Separate individual admission from group offerings.
- Compare equivalent price bases where possible.
- Preserve unknown group sizes without inventing per-person prices.
- Compare discounts only when ticket entitlements are comparable.
- Do not infer customer willingness to pay from listed prices.
- Investigate valid extreme prices rather than automatically removing them.

### Event-Level Analysis

Events with more published ticket tiers can disproportionately
influence tier-level statistics.

Report event-level summaries alongside tier-level summaries.

Potential event-level measures include minimum eligible admission
price and median eligible ticket price per event.

## 8. Statistical Analysis Framework

| Research Question | Candidate Method | Key Requirement |
|---|---|---|
| Price differences across event categories | Kruskal-Wallis | Eligible independent event-level observations |
| Price differences between two groups | Mann-Whitney U | Independent groups |
| Mean price differences | Welch's t-test | Appropriate sampling and distribution conditions |
| Matched ticket price differences | Wilcoxon signed-rank or paired analysis | Comparable within-event offerings |
| Complaint themes and low ratings | Chi-square or Fisher's exact | Appropriate contingency table and independence |
| Ordered variable association | Spearman correlation | Suitable paired observations |
| Estimate uncertainty | Bootstrap intervals | Resampling unit matches analytical grain |

### Statistical Reporting

Every executed statistical analysis must report:

- Research question
- Analytical sample definition
- Sample size
- Selected method
- Assumptions and diagnostic checks
- Estimated difference or association
- Effect size where appropriate
- Confidence interval where appropriate
- P-value where applicable
- Multiple-testing adjustment where necessary
- Practical business interpretation
- Research limitations

Statistical significance alone does not establish business importance.

Inferential statistics from a purposively collected sample must
not be presented as representative population estimates.

## 9. Customer Review Analysis Strategy

### Stage 1: Review Profiling

- Review counts by application and collection period
- Rating distributions
- Relevant language distribution
- Missing review content
- Event-related relevance coverage

### Stage 2: Complaint Classification

- Establish a reviewed complaint taxonomy.
- Manually label a documented validation sample.
- Apply interpretable classification methods.
- Permit multiple themes per review.
- Validate automated labels against reviewed examples.

### Stage 3: Model Evaluation

Where automated classification is used:

- Precision
- Recall
- F1-score
- Per-theme sample support
- Error analysis

Use multilabel evaluation methods for multilabel classifications.

Rating bands are not equivalent to textual sentiment labels.

### Stage 4: Business Interpretation

Identify recurring customer experience issues and connect them
to relevant documented platform capabilities and reported incidents.

Review frequency does not independently establish service failure rates.

## 10. Competitive Intelligence Strategy

Assess all eligible platforms using the same feature definitions.

Report separately:

- Confirmed capabilities
- Confirmed negative assessments
- Unknown assessments
- Conditional capabilities
- Platform-wide capabilities

A high documentation coverage score does not independently establish
superior product quality.

Potential opportunities must be supported by customer needs,
documented platform limitations or relevant incident evidence.

Unknown feature availability is a research gap, not a confirmed
competitive weakness.

## 11. Product Opportunity Framework

For each proposed improvement, document:

- Opportunity identifier
- Observed customer problem
- Supporting analytical finding
- Relevant evidence references
- Proposed product capability
- Expected customer benefit
- Proposed success metric
- Implementation assumptions
- Evidence strength
- Research or validation requirements

Candidate prioritization criteria:

| Criterion | Interpretation |
|---|---|
| Customer Impact | Expected benefit to affected customers |
| Evidence Strength | Quality and relevance of supporting observations |
| Strategic Fit | Alignment with the hypothetical product objectives |
| Implementation Effort | Proposed relative implementation complexity |
| Risk Reduction | Potential mitigation of documented trust concerns |

Any assigned prioritization score must be identified as an
analyst assessment rather than measured market demand.

Avoid presenting estimated engineering effort as a verified cost.

## 12. Dashboard Architecture

### Page 01: Executive Overview

Purpose: Summarize the collected research sample.

Planned visuals:

- Observed event count
- Observed platform count
- Verified pricing coverage
- Median eligible listed price
- Event category distribution
- Geographic listing distribution
- Monthly listing pattern
- Research coverage summary

### Page 02: Ticket Pricing Intelligence

Purpose: Understand advertised pricing structures.

Planned visuals:

- Paid ticket median
- Price interquartile range
- Minimum admission price distribution
- Price distributions by event category
- Ticket tier composition
- Comparable pricing differences
- Documented discounts
- Pricing coverage by platform

### Page 03: Competitive Intelligence

Purpose: Compare documented platform capabilities.

Planned visuals:

- Platform-feature matrix
- Evidence completeness
- Confirmed feature coverage
- Payment method comparison
- Conditional capability comparison
- Unverified feature assessments

### Page 04: Customer Voice and Trust

Purpose: Summarize reported incidents and relevant customer experiences.

Planned visuals:

- Reported incident count
- Incident issue distribution
- Incident trends
- Review rating distribution
- Complaint theme frequency
- Low-rating share
- Known platform attribution coverage

Review-related visuals remain conditional on verified review availability.

### Page 05: Product Opportunities

Purpose: Communicate evidence-supported business recommendations.

Planned visuals:

- Customer problem summary
- Evidence-to-opportunity mapping
- Proposed feature priorities
- Impact-effort matrix
- Recommended actions
- Research gaps

## 13. Power BI Data Model Strategy

Use a dimensional analytical model derived from the
normalized PostgreSQL database.

Candidate dimensions:

- DimPlatform
- DimDate
- DimCategory
- DimLocation
- DimFeature
- DimTheme

Candidate fact tables:

- FactEvents
- FactTicketTiers
- FactIncidents
- FactReviews
- FactPlatformFeatures

Bridge tables may be required for multilabel review analysis.

Relationships must preserve the intended analytical grain.

Avoid ambiguous filter paths and uncontrolled bidirectional
relationships.

Use role-specific date relationships where necessary.

Final model design will depend on validated data characteristics.

## 14. Metric Reconciliation

Selected headline metrics must be independently calculated using:

1. PostgreSQL.
2. Python.
3. Power BI.
4. Excel where appropriate.

Comparisons must use equivalent filters, date ranges,
eligibility rules and analytical grains.

Record metric definitions and reconciliation outcomes.

A discrepancy must be investigated before publishing
the corresponding dashboard metric.

## 15. Analytical Release Criteria

- Structural data validation passes.
- Required source verification is complete.
- Relevant warnings have been reviewed.
- Analytical grains are documented.
- Metrics reconcile across applicable tools.
- Statistical methods are justified.
- Dashboard filters behave as intended.
- Findings have traceable supporting evidence.
- Business recommendations acknowledge research limitations.
- Unsupported conclusions are excluded.

No analysis is considered completed solely because its
SQL query, notebook or dashboard visual has been created.
