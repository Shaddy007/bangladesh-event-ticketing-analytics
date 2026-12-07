# Bangladesh Event Ticketing — Market Intelligence

Evidence cut: 7 December 2026 (dataset collection date). Independent portfolio case study; proposed product decisions are not customer-validated or approved. Counts refer to collected records, not market-wide rates. Source IDs resolve through `data/processed/sources.csv`; incident and feature rows preserve original verification status. No fresh source audit was performed in this phase.

## Executive assessment
The sample supports exploring transparent checkout, trustworthy admission and accountable event changes. It does not establish addressable market size, conversion, revenue, platform reliability or willingness to pay.

## Listing coverage
82 platform-specific listings across 5 platforms. Dhaka accounts for 68 observed listings; use geographic expansion as a research question, not a demand forecast. Listings are not unique completed events.

| Platform | Collected listings |
|---|---:|
| Tickify | 31 |
| Quicket | 28 |
| Ticket Tomorrow | 16 |
| Shohoz | 4 |
| Tickyto | 3 |

Two attribution flags remain; do not interpret the platform breakdown as ticketing responsibility. Overall flagged records: EVT_0004, EVT_0025, EVT_0050, EVT_0076.

### Categories
- Festival: 23
- Concert: 23
- Theater & Culture: 13
- Other: 9
- Sports: 7
- Tech & Business: 5
- Comedy: 2

### Geography
- Dhaka: 68
- Chattogram: 8
- Cox's Bazar: 3
- Sylhet: 2
- Gopalganj: 1

## Pricing
49 of 82 listings have recorded prices (59.76%); 33 do not. The 106 published offerings have a median BDT 500.00 and mean BDT 1,635.81. The SQL scorecard records IQR BDT 1,058.00. Offerings mix registrations, bundles and admission, so these are not transaction prices. 17 records have documented separate fees; missing fees are not zero. Use comparable, positive, unflagged individual admission candidates for benchmarking.

## Trust evidence
- Cancellation / Postponement: 7
- Gatecrashing / Security: 5
- Refund Dispute: 4
- Black Market: 2
- Data Breach: 1
- Cyberattack / Outage: 1
- Ticket Scam: 1
- Fake Tickets: 1
- Other: 1

Verification: 13 Reported, 5 Confirmed and 5 Alleged. 11 missing incident dates; 20 lack a registered platform mapping. These are records, not rates or findings of fault.

## Competitor evidence
28 documented Y, 32 Unknown and 0 N across 60 assessments. Evidence completeness is 46.67%. Conditional features do not establish universal availability. No eligible app reviews were collected; sentiment and rating KPIs are N/A.

## Decision and next steps
1. Prototype status/refund transparency and secure admission.
2. Validate pricing display with sample checkout flows and provider fee rules.
3. Verify Unknown competitor features through official documentation and authorized product walkthroughs.
4. Interview buyers, organizers and check-in staff; test prototypes before committing delivery.

## Evidence index
- `data/processed/events.csv`, `event_analysis_context.csv`, `ticket_price_analysis_context.csv`
- `data/processed/incidents.csv`, `incident_platform_context.csv`, `platform_features.csv`, `review_collection_status.csv`
- `reports/sql-analysis/kpi_scorecard.csv` and `data/processed/sources.csv`
- `excel/Competitive-Gap-Analysis.xlsx`: assessment-level citations.
- `excel/Feature-Prioritization.xlsx`: incident IDs and URLs per proposed capability.
