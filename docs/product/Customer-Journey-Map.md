# Customer Journey Map

Evidence cut: 7 December 2026 (dataset collection date). Independent portfolio case study; proposed product decisions are not customer-validated or approved. Counts refer to collected records, not market-wide rates. Source IDs resolve through `data/processed/sources.csv`; incident and feature rows preserve original verification status. No fresh source audit was performed in this phase.

## Scope
Hypothesis map for a buyer; not an observed usability study. Organizer, finance/support and check-in roles are dependencies.

| Stage | Buyer goal | Evidence / potential friction | Proposed response |
|---|---|---|---|
| Discover | Find official event and venue | INC014 (Alleged); event attribution flags | P-09 official channel verification |
| Compare | Understand total price and eligibility | INC023 (Reported); 17 documented separate fees; mixed offering scopes | P-08 price disclosure |
| Checkout | Pay once and receive confirmation | INC007 (Reported) | P-05 recoverable checkout; P-06 restricted access |
| Receive / transfer | Hold a valid ticket | INC021 (Reported), INC001 and INC003 (Reported) | P-07 validation; P-04 transfer |
| Attend | Enter once without unnecessary delay | INC002, INC019, INC020 (Reported) | P-02 atomic redemption |
| Event change | Know the current schedule and options | INC013, INC015 (Confirmed) | P-01 cancellation management |
| Refund / support | Understand refund progress | INC008–INC010, INC012 (Alleged) | P-03 refund tracking |

## Research plan
Recruit buyers with varied event types, organizers, finance/support and check-in staff. Ask participants to walk through actual recent experiences without collecting payment credentials. Test task completion and comprehension with a prototype. Document consent, recruitment limitations and contradictory findings. No assumed personas, emotional scores or validated satisfaction claims.

## Evidence
Incident records and verification labels: `data/processed/incidents.csv`; source URLs mapped in the prioritization workbook. Pricing: `data/processed/ticket_price_analysis_context.csv`.
