# Research Methodology

## 1. Research Overview

| Attribute | Definition |
|---|---|
| Project | Bangladesh Event Ticketing: Price, Trust & Market Intelligence |
| Research Design | Observational and exploratory research |
| Research Approach | Mixed-method analysis |
| Data Type | Secondary, publicly available data |
| Sampling Method | Non-probability purposive sampling |
| Geographic Scope | Bangladesh |
| Event Research Period | 2023-2026 |
| Incident Research Period | 2022-2026 |
| Currency | BDT |
| Research Status | Planned |

This research combines quantitative pricing and rating analysis with
qualitative analysis of customer complaints, platform documentation
and published ticketing incidents.

The research does not assume that publicly observable data represents
the entire Bangladesh event ticketing market.

## 2. Research Objectives

- Understand advertised ticket pricing patterns.
- Compare documented ticketing platform capabilities.
- Identify recurring customer experience problems.
- Examine publicly reported ticketing trust incidents.
- Identify evidence-supported product differentiation opportunities.
- Evaluate the limitations of publicly available market information.

## 3. Units of Analysis

| Dataset | Unit of Analysis | Expected Grain |
|---|---|---|
| Platforms | Ticketing platform | One row per platform |
| Events | Platform-specific event listing | One row per distinct platform-event listing |
| Ticket Tiers | Advertised ticket offering | One row per distinct event-tier offering |
| Incidents | Distinct reported incident | One row per verified incident |
| Platform Features | Platform-feature assessment | One row per platform-feature pair in the analysis snapshot |
| Reviews | Relevant application review | One row per unique retained review |
| Review Themes | Review-theme association | One row per unique review-theme pair |
| Source Register | Evidence source | One row per source snapshot |
| Evidence Register | Record-field-source association | One row per supported observation |

The analytical grain must be established before joining datasets
or calculating metrics.

An event listed on multiple platforms must be identified as a
potential cross-platform duplicate. Counts of listings must not
be confused with counts of unique real-world events.

## 4. Data Source Hierarchy

| Priority | Source Type | Application |
|---|---|---|
| 1 | Official event listing | Event details and advertised ticket prices |
| 2 | Official platform documentation | Features, policies and payment capabilities |
| 3 | Official application store listing | Application availability and public reviews |
| 4 | Reputable published news report | Ticketing incidents and reported allegations |
| 5 | Official organizer announcement | Supporting event or cancellation evidence |

Secondary aggregators and unofficial social media posts may help
discover relevant sources but must not independently establish
unsupported factual observations.

Search engine snippets alone are insufficient for final verification.

## 5. Candidate Data Sources

### Ticketing Platforms

The following platforms are candidates for research:

| Platform | Intended Research Scope |
|---|---|
| Quicket | Events, prices, features and relevant application reviews |
| Get Set Rock | Events, prices, features and relevant application reviews |
| Ticket Tomorrow | Events, prices, features and relevant application reviews |
| Tickify | Events, prices, features and relevant application reviews |
| Shohoz | Event-specific services, features and relevant reviews |
| Tickyto | Events, prices and platform features |

The inclusion of a candidate platform does not establish its
current operational status or the availability of any feature.

Platform identities, official domains, application package IDs
and event-specific services must be verified during collection.

### News Sources

Candidate publications include:

- The Daily Star
- The Business Standard
- Prothom Alo
- Dhaka Tribune
- Bdnews24
- Bangladesh Sangbad Sangstha
- Daily Sun

Other reputable publications may be included if their reporting
provides sufficiently traceable and relevant evidence.

### Application Reviews

Public Google Play reviews may be collected using an appropriate
collection script, subject to applicable access restrictions.

Application package IDs must be verified against official
application store listings before collection.

Reviews for unrelated products or services must be excluded.

## 6. Sampling Strategy

### 6.1 Event Sampling

Apply purposive sampling across accessible platform listings,
event categories, locations and calendar periods.

Where possible, collect all eligible listings within the defined
collection frame rather than selecting only popular events.

Record the platform, discovery method, date range, pages examined
and collection date.

Do not claim that the resulting dataset is a random sample of
Bangladesh's event ticketing market.

### 6.2 Incident Sampling

Search for relevant reported incidents within the defined period.

Use consistent combinations of platform names, event names,
ticketing terminology and issue-specific search keywords.

Retain a search log to reduce undocumented selection bias.

### 6.3 Review Sampling

Collect reviews using documented application IDs, collection
settings, sorting methods, date filters and pagination rules.

Avoid selecting reviews only because they contain negative ratings.

Retain reviews with positive, neutral and negative experiences
when they satisfy the relevance criteria.

Country and language settings are collection parameters and do
not independently establish a reviewer's nationality or location.

## 7. Inclusion and Exclusion Criteria

### Events

Include:

- Events scheduled within the defined event research period.
- Events located in Bangladesh or explicitly targeting Bangladesh.
- Event listings with identifiable official source evidence.
- Listings with sufficiently clear event names and scheduled dates.
- Free and paid events with explicitly documented admission terms.

Exclude:

- Fabricated, demonstration or test events.
- Unresolved duplicate listings.
- Events outside the research scope.
- Listings with irreconcilable essential information.
- Events whose source evidence cannot be verified.

Distinguish past listings, future scheduled events, confirmed
cancellations and confirmed completed events where evidence permits.

A scheduled date alone does not establish that an event occurred.

### Ticket Tiers

Include:

- Explicitly advertised ticket prices denominated in BDT.
- Officially documented free admission.
- Clearly identified ticket categories and group offerings.
- Advertised prices associated with a verified event.

Exclude:

- Test tickets and placeholder prices.
- Guessed or estimated prices.
- Prices in other currencies without an explicitly published BDT value.
- Conflicting prices that cannot be resolved.
- Ticket offerings with no verified price.

### Incidents

Include:

- Reported incidents within the defined research period.
- Incidents directly related to event ticketing in Bangladesh.
- Incidents supported by identifiable reputable reporting.
- Allegations when clearly distinguished from confirmed findings.

Exclude:

- Unverified social media accusations.
- Unrelated transport or airline ticketing incidents.
- Duplicate reports describing the same occurrence.
- Incidents requiring unsupported platform attribution.

### Platform Features

Include:

- Features assessed using consistent definitions.
- Official product documentation and published policies.
- Event-specific evidence with clearly recorded applicability.
- Unverified assessments explicitly classified as Unknown.

Exclude:

- Features inferred only from competitor capabilities.
- Marketing statements that do not establish the assessed feature.
- Unsupported claims about security or technical implementation.

### Customer Reviews

Include:

- Authentic public application reviews.
- Reviews relevant to event discovery, booking or ticket management.
- Reviews with a valid rating and collection provenance.
- Relevant reviews written in English, Bangla or Banglish.

Exclude:

- Synthetic or manually invented reviews.
- Duplicate reviews.
- Reviews exclusively related to unrelated services.
- Spam or clearly irrelevant promotional content.
- Reviews that cannot be retained safely after privacy screening.

## 8. Source Verification Protocol

Every factual observation must be evaluated against its supporting
source before acceptance into the analytical dataset.

| Step | Verification Activity |
|---|---|
| SV-01 | Confirm the identity and relevance of the source |
| SV-02 | Open and inspect the actual source content |
| SV-03 | Record the exact source URL and access date |
| SV-04 | Verify that the extracted value appears in the source |
| SV-05 | Record an evidence locator or concise supporting description |
| SV-06 | Check relevant publication and event dates |
| SV-07 | Compare conflicting information where necessary |
| SV-08 | Assign a verification outcome |
| SV-09 | Document rejected or unresolved observations |
| SV-10 | Approve only source-supported records for analysis |

An accessible URL does not independently prove that every value
associated with the URL is correct.

Automated HTTP checks establish technical accessibility only.
Semantic verification must establish that the source supports
the specific extracted observation.

Previously generated research records must be independently
reverified before being accepted as final project data.

## 9. Data Provenance and Evidence Tracking

Maintain a source register with the following information:

- Source identifier
- Source URL
- Source type
- Publisher or platform
- Publication date when available
- Collection timestamp
- Retrieval status
- Verification status
- Evidence reference
- Research notes

Maintain a separate evidence register linking accepted observations
to their supporting sources.

Each evidence record should identify the dataset, record identifier,
supported field, source identifier and verification decision.

Ticket prices must have field-level evidence even if the primary
ticket tier dataset does not contain a source URL column.

For reviews, retain application identifiers, collection timestamps
and privacy-safe internal record identifiers.

Retain source snapshots only when permitted and necessary.
Restricted or personal information must not be publicly committed.

## 10. Data Collection Workflow

1. Identify candidate platforms and sources.
2. Verify official platform identities and source accessibility.
3. Define and record the collection frame.
4. Collect permitted source observations.
5. Record field-level provenance.
6. Review duplicates and conflicting values.
7. Apply inclusion and exclusion criteria.
8. Standardize accepted observations.
9. Run automated data quality validation.
10. Approve privacy-safe analytical datasets.
11. Load approved data into PostgreSQL.
12. Preserve collection and validation logs.

Raw inputs must remain separate from cleaned analytical outputs.

Collection scripts must respect applicable website restrictions,
rate limits and access controls.

Do not bypass authentication, CAPTCHA or access restrictions.

## 11. Standardization Rules

### 11.1 Event Categories

Use the following categories:

| Category | Definition |
|---|---|
| Concert | Music performances and live concerts |
| Comedy | Stand-up comedy and comedy shows |
| Tech & Business | Conferences, workshops and professional events |
| Sports | Sporting competitions and related events |
| Theater & Culture | Drama, exhibitions and cultural performances |
| Festival | Multi-activity festivals and themed celebrations |
| Other | Events not covered by the defined categories |

Assign categories based on the event's primary advertised purpose.

Where classification is ambiguous, document the rationale.

### 11.2 Geographic Standardization

Initial standardized city values:

- Dhaka
- Chattogram
- Sylhet
- Rajshahi
- Khulna
- Cox's Bazar
- Online

If an eligible event falls outside this list, preserve its actual
location and review the schema rather than assigning a false city.

Do not classify all surrounding districts as Dhaka solely for
convenience.

### 11.3 Ticket Tier Classification

| Tier Type | Definition |
|---|---|
| Early Bird | Explicit advance-purchase promotional tier |
| Student | Explicit student-restricted or student-discount tier |
| General | Standard individual admission |
| VIP | Explicit VIP admission |
| VVIP | Explicit VVIP admission |
| Group | Admission covering multiple people |
| Other | Unclassified or specialized ticket offerings |

Preserve the original published tier name.

Premium-sounding tier names must not automatically be classified
as VIP or VVIP without sufficient evidence.

### 11.4 Price Standardization

- Store advertised prices in BDT.
- Record zero only for explicitly free admission.
- Do not substitute missing prices with zero.
- Preserve separately stated fees when available.
- Distinguish individual and group ticket prices.
- Calculate per-person prices only when group size is confirmed.
- Do not combine base prices and fee-inclusive prices without disclosure.

### 11.5 Ticket Availability

| Value | Definition |
|---|---|
| Y | Explicitly identified as sold out |
| N | Explicitly available for purchase |
| Unknown | Availability cannot be established |

Registration closure and expired event dates do not independently
prove that all tickets were sold.

Availability represents the status observed at collection time.

## 12. Incident Classification

| Issue Type | Definition |
|---|---|
| Data Breach | Reported unauthorized exposure of protected information |
| Refund Dispute | Reported disagreement or failure involving ticket refunds |
| Black Market | Unauthorized resale or ticket scalping |
| Fake Tickets | Counterfeit or invalid admission tickets |
| Cancellation / Postponement | Event cancellation or scheduling disruption |
| Ticket Scam | Reported fraudulent ticketing transaction or promotion |
| Cyberattack / Outage | Reported cyber incident or service disruption |
| Gatecrashing / Security | Admission-control or venue-security failure |
| Other | Relevant incident outside the defined categories |

Assign a primary issue type to each incident.

Retain supporting notes when multiple issue types apply.

Unconfirmed allegations must remain explicitly identified as such.

Multiple articles reporting the same occurrence must be linked
as supporting sources rather than counted as separate incidents.

Incident occurrence dates and publication dates must be
distinguished. Do not invent an exact occurrence date.

## 13. Incident Severity Framework

| Severity | Classification Criteria |
|---|---|
| Low | Limited documented inconvenience with minimal demonstrated impact |
| Medium | Documented service disruption or customer inconvenience |
| High | Significant documented financial, privacy or security impact |
| Critical | Exceptionally severe documented impact supported by clear evidence |

Severity is an analyst-defined classification and does not
represent an official legal or regulatory determination.

Do not assign a severity level based only on a dramatic headline.

Where evidence is insufficient to establish severity, hold the
record for review rather than assigning an unsupported label.

## 14. Platform Feature Assessment

Assess the same standardized features for every eligible platform.

| Feature | Operational Definition |
|---|---|
| bKash Payment | Officially supported bKash payment method |
| Nagad Payment | Officially supported Nagad payment method |
| Card Payment (SSLCommerz) | Card payment explicitly supported through SSLCommerz |
| Interactive Seat Map | Customer-facing interactive seat selection |
| QR Code E-Ticket | Admission ticket containing a scannable QR code |
| Guest Checkout (No Login) | Purchase without mandatory account login |
| Dedicated Buyer Mobile App | Official mobile application supporting event ticket buyers |
| Gate Scanner App | Dedicated mobile application for admission scanning |
| In-App Refund Workflow | Refund request functionality within an application |
| Ticket Transferability | Supported transfer of ticket ownership or admission rights |
| Mandatory Photo ID Policy | Platform-wide mandatory photo identification policy |
| 2FA / Account Security | Explicitly documented account-level two-factor authentication |

### Assessment Values

| Value | Meaning |
|---|---|
| Y | Official evidence confirms the defined capability |
| N | Official evidence explicitly confirms absence or prohibition under the defined scope |
| Unknown | Available evidence does not establish either outcome |

Conditional capabilities must be recorded in supporting notes.

A feature offered for selected events does not automatically
establish a universal platform-wide feature or policy.

An email-based refund policy does not establish an in-app refund
workflow.

Payment-provider OTP does not establish account-level 2FA.

Missing documentation does not establish feature unavailability.

## 15. Customer Review Analysis

### 15.1 Rating Classification

| Rating | Rating Band |
|---|---|
| 1-2 stars | Low |
| 3 stars | Moderate |
| 4-5 stars | High |

Rating bands describe numerical ratings and must not be presented
as independently validated textual sentiment.

### 15.2 Candidate Complaint Themes

| Theme | Description |
|---|---|
| Payment Failure | Payment errors or unsuccessful transactions |
| Refund Problems | Delayed, disputed or unsuccessful refunds |
| Ticket Delivery | Missing or delayed ticket confirmation |
| Account and Login | Authentication or account access issues |
| Application Performance | Crashes, slowness or technical instability |
| Customer Support | Unresponsive or ineffective assistance |
| Pricing and Fees | Unexpected charges or pricing concerns |
| Event Cancellation | Complaints concerning event disruptions |
| Ticket Verification | QR code, gate entry or validation problems |
| Trust and Fraud | Reported deceptive or suspicious experiences |
| User Experience | Navigation, usability and interface concerns |
| Other | Relevant complaints outside the existing taxonomy |

Reviews may contain multiple complaint themes.

Validate and refine the proposed taxonomy using actual collected
reviews before finalizing the classification rules.

### 15.3 Text Classification

- Preserve relevant language characteristics during preprocessing.
- Support English, Bangla and Banglish content where feasible.
- Apply manual annotation to a documented validation sample.
- Evaluate automated classifications against reviewed labels.
- Report per-class precision, recall and F1-score where feasible.
- Document ambiguous examples and classification errors.
- Do not claim sentiment model accuracy without measured evidence.

Keyword-based classification may be used as an interpretable
baseline, but its limitations must be documented.

## 16. Quantitative Analysis Strategy

### Descriptive Statistics

- Frequencies and proportions
- Minimum and maximum
- Arithmetic mean
- Median
- Standard deviation
- Quartiles and percentiles
- Interquartile range
- Median absolute deviation

Report the relevant sample size with statistical summaries.

Use median and interquartile range alongside mean and standard
deviation when advertised price distributions are skewed.

### Comparative Analysis

Potential methods include:

| Method | Intended Application |
|---|---|
| Kruskal-Wallis test | Comparison across eligible independent price groups |
| Mann-Whitney U test | Comparison between eligible independent groups |
| Welch's t-test | Mean comparison when assumptions are appropriate |
| Chi-square test | Associations between categorical variables |
| Fisher's exact test | Categorical comparisons with small cell counts |
| Spearman correlation | Monotonic association between suitable variables |
| Bootstrap confidence interval | Uncertainty estimation under appropriate assumptions |
| Effect size | Magnitude of observed differences or associations |

These methods are candidates, not mandatory analyses.

Method selection must depend on actual data characteristics,
independence, sample size, measurement scale and research purpose.

Multiple tiers from the same event are potentially dependent.
Use event-level summaries or appropriate clustered methods when
the research question requires independent observations.

Account for potential confounding by event category, geography,
event date, ticket type and group size.

Where multiple tests are conducted, consider appropriate
multiple-comparison adjustments.

Inferential results from non-probability samples must not be
generalized to the entire market without sufficient justification.

## 17. Missing Data and Outlier Treatment

- Report missingness by dataset, platform and relevant category.
- Distinguish missing values from confirmed negative values.
- Do not impute unavailable advertised ticket prices.
- Do not convert Unknown platform features to N.
- Investigate unusually high or low prices against source evidence.
- Retain valid extreme prices when relevant to the research.
- Exclude erroneous observations only with documented justification.
- Evaluate complete-case selection bias where relevant.
- Disclose changes in analytical sample size.

An extreme price is not necessarily a data quality error.

## 18. Research Ethics and Privacy

- Collect only information necessary for the defined research.
- Respect applicable source access restrictions.
- Exclude reviewer names, contact details and profile information.
- Screen free-text reviews for identifying or sensitive information.
- Avoid publishing unnecessary verbatim review content.
- Use aggregate reporting and privacy-safe excerpts where appropriate.
- Do not collect leaked personal records.
- Cite published reports when analyzing data breach incidents.
- Do not access private databases or restricted platform systems.
- Protect credentials using local environment variables.

## 19. Research Limitations and Bias

| Limitation | Analytical Implication |
|---|---|
| Selection bias | Collected events may not represent all market activity |
| Geographic bias | Urban events may be overrepresented |
| Historical availability bias | Older listings may have disappeared |
| Pricing coverage bias | Events with published prices may differ from other events |
| Review self-selection bias | Reviewers may differ from the wider customer population |
| News reporting bias | Reported incidents may differ from actual incident frequency |
| Documentation bias | Features may exist without public documentation |
| Temporal inconsistency | Feature assessments may reflect different collection dates |
| Confounding | Price differences may reflect event characteristics rather than platform effects |

Report these limitations when interpreting findings and
developing business recommendations.

## 20. Research Quality and Acceptance

A dataset is eligible for analytical use only when:

- Essential factual observations have supporting evidence.
- Required schema and domain checks pass.
- Primary and foreign keys are valid.
- Duplicate observations are resolved.
- Unsupported records are rejected or held for review.
- Missing and unknown values are transparently represented.
- Privacy requirements are satisfied.
- Collection dates and source provenance are available.
- Transformation rules are reproducible.
- Analytical limitations are documented.

Record counts and verification results must be calculated from
actual datasets rather than predetermined targets.

## 21. Reproducibility and Version Control

Maintain:

- Versioned collection and transformation scripts
- Dependency specifications and resolved dependency versions
- Data collection configuration
- Source and evidence registers
- Research search logs
- Data rejection and conflict-resolution logs
- Data quality validation reports
- Database schema and analytical SQL scripts
- Reproducible notebooks
- Metric reconciliation records

Record the data collection cutoff and dataset version for every
published analytical report.

The final portfolio must distinguish planned methodology from
completed research and verified analytical results.
