# Data Dictionary

## 1. Overview

Project: Bangladesh Event Ticketing: Price, Trust & Market Intelligence

Database: bd_event_ticketing

Database engine: PostgreSQL

Database schema: ticketing

Encoding: UTF-8

Currency: BDT

Date format: ISO 8601 (YYYY-MM-DD)

Collection timezone: Asia/Dhaka

Status: Proposed schema, pending data collection and validation

## 2. Platforms

Grain: One row per verified ticketing platform.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| platform_id | VARCHAR(20) | PK | Internal platform identifier |
| platform_name | TEXT | Unique, Required | Standardized platform name |
| official_url | TEXT | Required | Verified official website |
| source_id | VARCHAR(20) | FK, Required | Supporting source |
| date_verified | DATE | Required | Identity verification date |

## 3. Sources

Grain: One row per collected source snapshot.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| source_id | VARCHAR(20) | PK | Unique source identifier |
| source_url | TEXT | Required | Exact source URL |
| source_type | TEXT | Required | Source classification |
| publisher | TEXT | Required | Publishing organization |
| published_date | DATE | Nullable | Verified publication date |
| accessed_at | TIMESTAMPTZ | Required | Collection timestamp |
| retrieval_status | TEXT | Required | Source accessibility outcome |
| verification_status | TEXT | Required | Semantic verification outcome |
| snapshot_path | TEXT | Nullable | Permitted local evidence location |
| content_hash | VARCHAR(64) | Nullable | SHA-256 hash of retained evidence |
| notes | TEXT | Nullable | Research limitations and observations |

Allowed source types:

- Event Listing
- Platform Documentation
- News Article
- App Store
- Organizer Announcement

Allowed retrieval statuses:

- Accessible
- Restricted
- Unavailable

Allowed verification statuses:

- Verified
- Pending
- Rejected

## 4. Events

Grain: One row per distinct platform-specific event listing.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| event_id | VARCHAR(20) | PK | Unique event listing identifier |
| platform_id | VARCHAR(20) | FK, Required | Listing platform |
| event_group_id | VARCHAR(20) | Nullable | Reviewed cross-platform event grouping |
| event_name | TEXT | Required | Published event name |
| category | TEXT | Required | Standardized event category |
| city | TEXT | Required | Verified standardized location |
| venue | TEXT | Nullable | Published venue name |
| event_date | DATE | Required | Scheduled event start date |
| event_status | TEXT | Required | Evidence-supported event status |
| date_collected | DATE | Required | Observation date |
| source_id | VARCHAR(20) | FK, Required | Official supporting source |

Allowed categories:

- Concert
- Comedy
- Tech & Business
- Sports
- Theater & Culture
- Festival
- Other

Allowed event statuses:

- Scheduled
- Completed
- Cancelled
- Postponed
- Unknown

A past scheduled date does not independently confirm completion.

Event listing counts are not necessarily unique real-world event counts.

## 5. Ticket Tiers

Grain: One row per distinct advertised ticket offering within an event.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| tier_id | VARCHAR(20) | PK | Unique ticket tier identifier |
| event_id | VARCHAR(20) | FK, Required | Associated event listing |
| tier_name | TEXT | Required | Published ticket tier name |
| tier_type | TEXT | Required | Standardized tier classification |
| price_bdt | INTEGER | Non-negative | Advertised ticket price in BDT |
| price_basis | TEXT | Required | Base, fee-inclusive or unspecified price |
| service_fee_bdt | NUMERIC(12,2) | Nullable, Non-negative | Separately documented service fee |
| group_size | INTEGER | Nullable, Positive | Confirmed number of admissions |
| sold_out | TEXT | Required | Observed availability status |
| date_collected | DATE | Required | Price observation date |
| source_id | VARCHAR(20) | FK, Required | Exact pricing evidence source |

Allowed tier types:

- Early Bird
- Student
- General
- VIP
- VVIP
- Group
- Other

Allowed price basis values:

- Base
- Fee Inclusive
- Unknown

Allowed sold_out values:

- Y
- N
- Unknown

Price zero represents explicitly documented free admission.

Missing prices must not be converted to zero.

Group ticket prices must not be treated as individual admission prices.

A ticket tier is a listed offering, not an individual ticket sale.

## 6. Incidents

Grain: One row per distinct reported ticketing incident.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| incident_id | VARCHAR(20) | PK | Unique incident identifier |
| incident_date | DATE | Nullable | Verified occurrence date |
| reported_on | DATE | Nullable | Publication or reporting date |
| platform_id | VARCHAR(20) | FK, Nullable | Evidence-supported platform attribution |
| event_name | TEXT | Nullable | Associated event name |
| issue_type | TEXT | Required | Primary incident category |
| description | TEXT | Required | Concise factual summary |
| severity | TEXT | Required | Analyst-defined impact classification |
| verification_status | TEXT | Required | Nature of the reported finding |
| source_id | VARCHAR(20) | FK, Required | Primary published news source |

Allowed issue types:

- Data Breach
- Refund Dispute
- Black Market
- Fake Tickets
- Cancellation / Postponement
- Ticket Scam
- Cyberattack / Outage
- Gatecrashing / Security
- Other

Allowed severity levels:

- Low
- Medium
- High
- Critical

Allowed verification statuses:

- Reported
- Alleged
- Confirmed

Unknown platform attribution is stored as SQL NULL.

Occurrence dates and publication dates must not be confused.

Records without a verified exact occurrence date must not be
exported using an invented incident_date.

Incident counts do not represent platform failure rates.

## 7. Platform Features

Grain: One row per platform-feature pair in the current assessment snapshot.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| platform_id | VARCHAR(20) | PK, FK | Assessed platform |
| feature | TEXT | PK | Standardized feature name |
| available | TEXT | Required | Y, N or Unknown |
| applicability | TEXT | Required | Platform-wide, conditional or unknown |
| source_id | VARCHAR(20) | FK, Required | Reviewed official evidence |
| date_checked | DATE | Required | Assessment date |
| notes | TEXT | Nullable | Conditions and evidence limitations |

Standardized features:

1. bKash Payment
2. Nagad Payment
3. Card Payment (SSLCommerz)
4. Interactive Seat Map
5. QR Code E-Ticket
6. Guest Checkout (No Login)
7. Dedicated Buyer Mobile App
8. Gate Scanner App
9. In-App Refund Workflow
10. Ticket Transferability
11. Mandatory Photo ID Policy
12. 2FA / Account Security

Availability definitions:

- Y: Explicitly confirmed capability.
- N: Explicitly confirmed absence under the defined assessment scope.
- Unknown: Evidence is insufficient.

Unknown values must not be interpreted as unavailable features.

## 8. Reviews

Grain: One row per unique relevant and privacy-screened application review.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| review_id | VARCHAR(64) | PK | Privacy-safe internal review identifier |
| platform_id | VARCHAR(20) | FK, Required | Associated platform |
| app_package_id | TEXT | Required | Verified application package identifier |
| review_date | DATE | Nullable | Original review date |
| review_text | TEXT | Nullable | Privacy-screened review content |
| rating | SMALLINT | 1-5 | Original numerical rating |
| language | TEXT | Required | Detected or reviewed language |
| relevance_status | TEXT | Required | Review relevance assessment |
| date_collected | DATE | Required | Collection date |
| source_id | VARCHAR(20) | FK, Required | Application review collection source |

Allowed language values:

- English
- Bangla
- Banglish
- Other
- Unknown

Allowed relevance statuses:

- Relevant
- Irrelevant
- Uncertain

Only relevant, privacy-screened reviews are eligible for publication
and customer experience analysis.

Reviewer names, email addresses, phone numbers and profile links
must not be retained.

## 9. Themes

Grain: One row per complaint theme.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| theme_id | VARCHAR(20) | PK | Unique complaint theme identifier |
| theme_name | TEXT | Unique, Required | Standardized theme name |
| description | TEXT | Required | Theme definition |

Candidate themes are defined in Research-Methodology.md.

The final taxonomy will be reviewed against collected customer reviews.

## 10. Review Themes

Grain: One row per unique review-theme association.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| review_id | VARCHAR(64) | PK, FK | Associated review |
| theme_id | VARCHAR(20) | PK, FK | Associated complaint theme |
| classification_method | TEXT | Required | Classification approach |
| validation_status | TEXT | Required | Annotation validation outcome |

Multiple themes may be associated with one review.

Allowed classification methods:

- Manual
- Rule Based
- Model Assisted

Allowed validation statuses:

- Pending
- Reviewed
- Rejected

## 11. Evidence

Grain: One row per record-field-source verification observation.

| Column | Data Type | Constraint | Description |
|---|---|---|---|
| evidence_id | BIGINT | PK | Generated evidence identifier |
| dataset_name | TEXT | Required | Dataset containing the observation |
| record_id | TEXT | Required | Associated record identifier |
| field_name | TEXT | Required | Verified field |
| source_id | VARCHAR(20) | FK, Required | Supporting source |
| evidence_locator | TEXT | Nullable | Section or location within source |
| observed_value | TEXT | Nullable | Privacy-safe source-supported value |
| verification_status | TEXT | Required | Field-level verification decision |
| checked_at | TIMESTAMPTZ | Required | Verification timestamp |
| notes | TEXT | Nullable | Conflict or verification explanation |

Allowed verification statuses:

- Verified
- Pending
- Rejected
- Inconclusive

The record_id field is a logical reference to different tables.

Its validity must be checked through the data validation pipeline.

For platform features, the logical record key combines platform_id
and feature.

## 12. Identifier Standards

| Entity | Format Example |
|---|---|
| Platform | PLT_0001 |
| Source | SRC_0001 |
| Event | EVT_0001 |
| Event Group | GRP_0001 |
| Ticket Tier | TIER_0001 |
| Incident | INC001 |
| Theme | THM_0001 |
| Review | Stable internal privacy-safe identifier |
| Evidence | Database-generated integer |

These are identifier format examples, not collected observations.

## 13. Missing Data Policy

| Situation | Representation |
|---|---|
| Unknown incident platform | SQL NULL |
| Missing incident occurrence date | SQL NULL |
| Missing event venue | SQL NULL |
| Unknown feature availability | Unknown |
| Unknown sold-out status | Unknown |
| Unknown group size | SQL NULL |
| Missing service fee information | SQL NULL |
| Unavailable ticket price | Exclude from accepted ticket tier records |
| Explicitly free admission | 0 |

Unknown, NULL and zero represent different analytical conditions.

## 14. Dataset Relationships

- Platforms to Events: one-to-many.
- Events to Ticket Tiers: one-to-many.
- Platforms to Incidents: one-to-many with optional attribution.
- Platforms to Platform Features: one-to-many.
- Platforms to Reviews: one-to-many.
- Reviews to Themes: many-to-many through Review Themes.
- Sources to factual observations: one-to-many.
- Evidence to Sources: many-to-one.

Do not directly join multiple fact tables by platform_id without
pre-aggregation, because doing so may inflate analytical metrics.

## 15. Raw-to-Database Mapping

The original CSV headers are preserved in raw data files.

Platform names are mapped to verified platform identifiers.

Source URLs are registered in the Sources table and referenced
through source_id.

Additional provenance, status and classification fields are
populated during verified data collection and transformation.

Original values must not be silently overwritten.

## 16. Schema Change Policy

Any change to table grain, column definitions, allowed domains
or business rules must be documented before data publication.

Database constraints establish structural integrity but do not
independently establish factual source accuracy.

All accepted data remains subject to semantic source verification
and automated data quality checks.
