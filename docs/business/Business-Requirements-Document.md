# Business Requirements Document (BRD)

## 1. Document Information

| Attribute | Details |
|---|---|
| Project | Bangladesh Event Ticketing: Price, Trust & Market Intelligence |
| Document Version | 1.0 |
| Status | Proposed |
| Project Type | Independent Analytics Portfolio |
| Target Market | Bangladesh |
| Related Document | Project-Charter.md |

## 2. Executive Summary

This project proposes an analytical decision-support solution for
understanding Bangladesh's digital event ticketing ecosystem.

The solution will consolidate publicly available event listings,
advertised ticket prices, platform capabilities, customer reviews
and reported ticketing incidents into a structured analytical model.

The resulting analysis will support competitor assessment, pricing
decisions, customer experience improvements and product prioritization.

The business scenario is hypothetical and does not represent an
engagement with an actual commercial client.

## 3. Business Needs

| ID | Business Need | Expected Outcome |
|---|---|---|
| BN-01 | Consolidated market information | A structured and traceable research dataset |
| BN-02 | Pricing transparency | Better understanding of advertised ticket prices |
| BN-03 | Competitive intelligence | Comparable platform capability information |
| BN-04 | Customer experience visibility | Identification of recurring customer complaints |
| BN-05 | Trust and operational risk awareness | Understanding of reported ticketing incidents |
| BN-06 | Evidence-based product planning | Justified product improvement recommendations |
| BN-07 | Accessible business reporting | Interactive and understandable decision-support reports |

## 4. Stakeholder Requirements

| Stakeholder | Requirement |
|---|---|
| Business Leadership | Understand observed market patterns and strategic opportunities |
| Product Manager | Identify customer needs and prioritize product capabilities |
| Pricing Manager | Compare advertised prices and ticket tier structures |
| Operations Manager | Understand reported operational disruptions |
| Customer Experience Team | Identify recurring complaints and service issues |
| Risk and Compliance Team | Understand documented trust-related concerns |
| Marketing Team | Explore observed event categories and geographic patterns |
| Data Analyst | Access validated and reproducible analytical datasets |

## 5. Business Requirements

| ID | Requirement | Priority | Business Question |
|---|---|---|---|
| BR-001 | Consolidate verified event listings across multiple ticketing platforms | Must Have | BQ-01 to BQ-04 |
| BR-002 | Capture publicly advertised ticket tiers and prices | Must Have | BQ-05 to BQ-10 |
| BR-003 | Compare ticket pricing across relevant event categories | Must Have | BQ-05 to BQ-10 |
| BR-004 | Identify documented ticketing trust incidents | Must Have | BQ-11, BQ-12, BQ-15 |
| BR-005 | Analyze authentic customer reviews where relevant reviews are available | Should Have | BQ-13 to BQ-15 |
| BR-006 | Compare standardized platform features | Must Have | BQ-16 to BQ-19 |
| BR-007 | Identify documented customer pain points | Must Have | BQ-13 to BQ-15, BQ-19 |
| BR-008 | Provide interactive analytical dashboards | Must Have | BQ-01 to BQ-19 |
| BR-009 | Generate evidence-based product recommendations | Must Have | BQ-20 to BQ-23 |
| BR-010 | Maintain traceable and reproducible research evidence | Must Have | All |
| BR-011 | Communicate data coverage and analytical limitations | Must Have | All |
| BR-012 | Apply appropriate statistical comparisons where sample quality permits | Should Have | BQ-10, BQ-14 |
| BR-013 | Present findings through an executive summary | Must Have | BQ-20 to BQ-23 |
| BR-014 | Develop a proposed product feature prioritization matrix | Should Have | BQ-20, BQ-21 |

## 6. Functional Requirements

### 6.1 Data Collection

| ID | Requirement | Related BR |
|---|---|---|
| FR-001 | Collect event names, dates, venues, cities, categories and platforms from verified sources | BR-001 |
| FR-002 | Assign unique event identifiers | BR-001 |
| FR-003 | Capture published ticket tier names and BDT prices | BR-002 |
| FR-004 | Link every ticket tier to its corresponding event | BR-002 |
| FR-005 | Record source URLs and collection dates | BR-010 |
| FR-006 | Collect reported incidents from reputable news sources | BR-004 |
| FR-007 | Collect platform feature evidence from official sources | BR-006 |
| FR-008 | Collect relevant public application reviews where available and permitted | BR-005 |
| FR-009 | Exclude unnecessary personal information from retained datasets | BR-005, BR-010 |
| FR-010 | Preserve conflicting or rejected records in an auditable rejection log without retaining unnecessary personal data | BR-010, BR-011 |

### 6.2 Data Processing and Validation

| ID | Requirement | Related BR |
|---|---|---|
| FR-011 | Standardize platform names and categorical values | BR-001, BR-006 |
| FR-012 | Normalize dates to ISO 8601 format | BR-001, BR-004 |
| FR-013 | Detect duplicate events, tiers, incidents and reviews | BR-010 |
| FR-014 | Validate primary and foreign keys | BR-010 |
| FR-015 | Validate numeric ticket prices and currency | BR-002 |
| FR-016 | Distinguish missing information from confirmed negative values | BR-006, BR-011 |
| FR-017 | Generate an automated data quality report | BR-010 |
| FR-018 | Load validated datasets into PostgreSQL | BR-010 |

### 6.3 Analytical Requirements

| ID | Requirement | Related BR |
|---|---|---|
| FR-019 | Calculate observed event counts and category distributions | BR-001 |
| FR-020 | Calculate minimum, maximum, mean and median advertised prices | BR-003 |
| FR-021 | Calculate price percentiles and measures of dispersion | BR-003, BR-012 |
| FR-022 | Compare ticket tiers within comparable event groups | BR-003 |
| FR-023 | Identify documented early-bird and student discounts | BR-003 |
| FR-024 | Summarize reported incidents by date, issue type and severity | BR-004 |
| FR-025 | Analyze review rating distributions where data is available | BR-005 |
| FR-026 | Categorize recurring review complaint themes | BR-005, BR-007 |
| FR-027 | Analyze associations between complaint themes and ratings where appropriate | BR-012 |
| FR-028 | Produce a standardized platform feature comparison | BR-006 |
| FR-029 | Measure source and pricing coverage | BR-011 |
| FR-030 | Report unverified platform features separately | BR-006, BR-011 |

### 6.4 Reporting and Decision Support

| ID | Requirement | Related BR |
|---|---|---|
| FR-031 | Provide an executive overview dashboard | BR-008 |
| FR-032 | Provide a ticket pricing intelligence dashboard | BR-008 |
| FR-033 | Provide a competitive intelligence dashboard | BR-008 |
| FR-034 | Provide a customer voice and trust dashboard subject to data availability | BR-008 |
| FR-035 | Provide a product opportunities dashboard | BR-008, BR-009 |
| FR-036 | Support relevant platform, category, geography and date filters | BR-008 |
| FR-037 | Present metric definitions and applicable limitations | BR-011 |
| FR-038 | Link recommendations to analytical evidence | BR-009 |
| FR-039 | Produce a proposed feature prioritization matrix | BR-014 |
| FR-040 | Produce an executive recommendation report | BR-013 |

## 7. Non-Functional Requirements

| ID | Category | Requirement | Acceptance Criterion |
|---|---|---|---|
| NFR-001 | Accuracy | Retain only source-supported factual records | Every retained factual record has traceable evidence |
| NFR-002 | Integrity | Maintain valid relational constraints | Zero orphan foreign keys and duplicate primary keys |
| NFR-003 | Reproducibility | Maintain repeatable data transformations | Same input and configuration produce equivalent analytical outputs |
| NFR-004 | Privacy | Exclude unnecessary personal information | Published datasets pass privacy review |
| NFR-005 | Security | Protect credentials and local configuration | No passwords or secrets committed to Git |
| NFR-006 | Maintainability | Organize scripts into meaningful modules | Collection, cleaning and validation components are separated |
| NFR-007 | Usability | Present understandable dashboard metrics | Visuals include meaningful labels, units and definitions |
| NFR-008 | Traceability | Maintain links from findings to data sources | Findings can be traced to supporting records |
| NFR-009 | Transparency | Disclose missing data and sampling limitations | Relevant limitations accompany analytical findings |
| NFR-010 | Portability | Maintain documented environment configuration | Dependency versions and setup instructions are available |
| NFR-011 | Consistency | Maintain consistent analytical metrics | SQL, Python and Power BI metrics reconcile for equivalent filters |
| NFR-012 | Reliability | Detect invalid records before publication | Automated validation checks pass before dataset release |

## 8. Business Rules

| ID | Business Rule |
|---|---|
| RULE-001 | Event research includes records dated between 2023 and 2026 |
| RULE-002 | Incident research includes records dated between 2022 and 2026 |
| RULE-003 | Every event must have a verified source URL |
| RULE-004 | Every ticket tier must reference an existing event |
| RULE-005 | Ticket prices must be recorded in BDT |
| RULE-006 | Zero represents explicitly documented free admission |
| RULE-007 | Missing prices must not be converted to zero |
| RULE-008 | Ticket availability must not be inferred from an expired event |
| RULE-009 | Sold-out status does not establish the number of tickets sold |
| RULE-010 | Platform features must use Y, N or Unknown |
| RULE-011 | Unknown feature availability must not be treated as unavailable |
| RULE-012 | Incidents must not be attributed to a platform without supporting evidence |
| RULE-013 | Incident severity is an analyst-defined classification |
| RULE-014 | Reviews must not contain retained reviewer names or contact information |
| RULE-015 | Advertised ticket prices must not be interpreted as revenue |
| RULE-016 | Observed event counts must not be interpreted as market share |
| RULE-017 | Incident counts must not be interpreted as platform failure rates |
| RULE-018 | Review ratings must not be interpreted as representative customer satisfaction without evidence |
| RULE-019 | Statistical association must not be presented as causation |
| RULE-020 | Future scheduled events must be distinguished from past event listings during analysis |
| RULE-021 | Group ticket prices must not be compared with individual prices without appropriate normalization |
| RULE-022 | Conditional platform features must not be presented as universally available |
| RULE-023 | Duplicate reporting of the same incident must not inflate incident counts |
| RULE-024 | Research targets must never justify fabricated or extrapolated records |

## 9. KPI Definitions

| ID | KPI | Definition |
|---|---|---|
| KPI-001 | Observed Events | Count of distinct validated event identifiers |
| KPI-002 | Observed Platforms | Count of distinct platforms in the relevant analytical sample |
| KPI-003 | Ticket Tier Count | Count of distinct validated ticket tier identifiers |
| KPI-004 | Median Listed Price | Median advertised price among eligible ticket tier records |
| KPI-005 | Mean Listed Price | Arithmetic mean of eligible advertised ticket prices |
| KPI-006 | Event Pricing Coverage | Distinct events with at least one eligible price divided by observed events |
| KPI-007 | Price Interquartile Range | 75th price percentile minus 25th price percentile |
| KPI-008 | Reported Incident Count | Count of distinct validated incident identifiers |
| KPI-009 | Documented Feature Coverage | Confirmed Y features divided by assessed applicable features |
| KPI-010 | Feature Evidence Completeness | Features classified Y or N divided by assessed features |
| KPI-011 | Average Review Rating | Arithmetic mean of valid collected review ratings |
| KPI-012 | Low Rating Share | Reviews rated 1 or 2 divided by all valid collected reviews |
| KPI-013 | Complaint Theme Frequency | Count of distinct reviews assigned to a specific complaint theme |
| KPI-014 | Source Traceability Rate | Retained factual records with traceable evidence divided by all retained factual records |

Each KPI must disclose its analytical grain, filter context,
applicable exclusions and denominator where relevant.

Ticket-tier-level price statistics must be distinguished from
event-level price statistics. Complaint themes may overlap when
one review contains multiple issues.

## 10. Proposed Business Process

1. Identify public data sources.
2. Verify source accessibility and relevance.
3. Collect source-supported records.
4. Preserve permitted source evidence and provenance.
5. Clean and standardize collected information.
6. Validate data integrity and privacy requirements.
7. Load accepted records into PostgreSQL.
8. Execute SQL and Python analyses.
9. Reconcile analytical metrics.
10. Develop Power BI dashboards.
11. Translate findings into business recommendations.
12. Document limitations and publish approved portfolio outputs.

Invalid or unverifiable records must be excluded from the analytical
dataset and documented according to the data quality framework.

## 11. MoSCoW Prioritization

### Must Have

- Verified and traceable data
- Pricing analysis
- Platform feature comparison
- Reported incident analysis
- Automated data validation
- PostgreSQL analytical database
- Interactive Power BI reports
- Evidence-based recommendations

### Should Have

- Customer review analysis
- Appropriate statistical comparisons
- Excel data quality audit
- Product feature prioritization
- Reproducible collection scripts

### Could Have

- Multilingual complaint classification
- Automated source change detection
- Geographic visualizations where coverage is sufficient
- Additional comparative statistical models

### Will Not Have

- Unsupported market size estimates
- Revenue forecasting without transaction data
- Synthetic observations
- Production payment integration
- Unauthorized security testing
- Predictive models without a justified analytical purpose

## 12. Assumptions and Dependencies

| ID | Assumption or Dependency |
|---|---|
| AD-001 | Relevant official event listings remain publicly accessible |
| AD-002 | Published prices are sufficiently detailed for meaningful comparisons |
| AD-003 | Platform documentation can establish at least some standardized features |
| AD-004 | Reputable news sources provide relevant incident evidence |
| AD-005 | Relevant application reviews may be available for selected platforms |
| AD-006 | Data collection must comply with applicable access restrictions |
| AD-007 | PostgreSQL and Python environments must remain functional |
| AD-008 | Statistical methods depend on sample quality and size |
| AD-009 | Power BI Desktop is available for dashboard development |

## 13. Risks and Mitigation

| ID | Risk | Proposed Mitigation |
|---|---|---|
| RISK-001 | Historical event listings become inaccessible | Retain permitted evidence and document unavailable sources |
| RISK-002 | Ticket prices disappear after registration closes | Report pricing coverage and exclude unsupported prices |
| RISK-003 | Duplicate events appear across sources | Apply entity matching and manual verification |
| RISK-004 | Reviews contain personal information | Remove unnecessary identifiers and sensitive content |
| RISK-005 | Reviews relate to non-event services | Apply explicit event-related relevance criteria |
| RISK-006 | Platform documentation is incomplete | Retain Unknown instead of inferring feature absence |
| RISK-007 | News coverage is uneven across platforms | Avoid unsupported platform reliability rankings |
| RISK-008 | Sample is concentrated in Dhaka or selected categories | Report coverage and stratify analysis where appropriate |
| RISK-009 | Data joins inflate record counts | Validate analytical grain and relationship cardinality |
| RISK-010 | Statistical comparisons are misleading | Evaluate dependence, confounding and sample limitations |
| RISK-011 | Credentials are accidentally published | Use environment variables and repository privacy checks |
| RISK-012 | Dataset targets encourage low-quality collection | Prioritize verified evidence over record counts |

## 14. Business Acceptance Criteria

| ID | Acceptance Criterion | Verification Method |
|---|---|---|
| AC-001 | All retained event records are source-supported | Source audit |
| AC-002 | All ticket tiers reference valid events | Foreign-key validation |
| AC-003 | All retained prices are valid non-negative BDT values | Schema validation |
| AC-004 | Duplicate primary keys are absent | Database constraints and automated tests |
| AC-005 | Feature availability values follow standardized definitions | Domain validation and evidence review |
| AC-006 | Retained incidents have reputable supporting sources | Source audit |
| AC-007 | Published review data contains no unnecessary personal identifiers | Privacy review |
| AC-008 | Equivalent SQL, Python and Power BI metrics reconcile | Metric reconciliation |
| AC-009 | Dashboard visuals display appropriate units and context | Dashboard review |
| AC-010 | Recommendations have traceable supporting findings | Evidence mapping |
| AC-011 | Relevant sampling and coverage limitations are documented | Documentation review |
| AC-012 | Project setup and data processing steps are reproducible | Reproduction test |
| AC-013 | No unsupported sales, revenue or market share claims appear | Final analytical review |
| AC-014 | Conditional or unavailable deliverables are transparently documented | Scope and deliverable review |

## 15. Requirements Traceability

| Business Requirement | Planned Deliverable | Acceptance Criteria |
|---|---|---|
| BR-001 | Validated Events Dataset | AC-001, AC-004 |
| BR-002 | Validated Ticket Tiers Dataset | AC-002, AC-003 |
| BR-003 | Pricing Analysis | AC-008, AC-009, AC-013 |
| BR-004 | Validated Incidents Dataset | AC-006, AC-011 |
| BR-005 | Customer Review Analysis | AC-007, AC-014 |
| BR-006 | Platform Feature Matrix | AC-005 |
| BR-007 | Customer Pain Point Analysis | AC-010, AC-011 |
| BR-008 | Power BI Dashboard | AC-008, AC-009 |
| BR-009 | Business Recommendations | AC-010, AC-013 |
| BR-010 | Data Pipeline and Validation Report | AC-001, AC-004, AC-012 |
| BR-011 | Research Limitations Documentation | AC-011, AC-014 |
| BR-012 | Statistical Analysis | AC-010, AC-011, AC-014 |
| BR-013 | Executive Report | AC-010, AC-013 |
| BR-014 | Product Prioritization Matrix | AC-010, AC-014 |

## 16. Change Management

Changes to project scope, data sources, analytical methods or business
requirements must be documented with their rationale and impact.

Requirements that cannot be fulfilled due to legitimate data
limitations must be marked as deferred, partially fulfilled or
not applicable rather than reported as completed.

## 17. Approval and Completion

This document represents the proposed requirements baseline for an
independent portfolio project.

Requirements will be evaluated against actual deliverables and
verified evidence during final project validation.

No external stakeholder approval or completed execution is claimed.
