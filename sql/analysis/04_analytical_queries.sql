-- SQL-001: Market dataset overview

SELECT
    (SELECT COUNT(*) FROM ticketing.platforms) AS registered_platforms,
    (SELECT COUNT(DISTINCT platform_id) FROM ticketing.events)
        AS observed_platforms,
    (SELECT COUNT(*) FROM ticketing.events) AS observed_event_listings,
    (SELECT COUNT(DISTINCT city) FROM ticketing.events) AS observed_cities,
    (SELECT COUNT(*) FROM ticketing.ticket_tiers) AS ticket_tiers,
    (SELECT COUNT(*) FROM ticketing.incidents) AS reported_incidents,
    (SELECT COUNT(*) FROM ticketing.platform_features) AS feature_assessments,
    (SELECT COUNT(*) FROM ticketing.reviews
     WHERE relevance_status = 'Relevant') AS eligible_reviews;


-- SQL-002: Event listing distribution by platform

WITH platform_counts AS (
    SELECT
        platform_name,
        COUNT(*) AS observed_listings,
        COUNT(*) FILTER (
            WHERE platform_review_required = 'N'
        ) AS unflagged_attribution_listings
    FROM v_events
    GROUP BY platform_name
)
SELECT
    *,
    ROUND(
        100.0 * observed_listings
        / NULLIF(SUM(observed_listings) OVER (), 0),
        2
    ) AS collected_sample_share_pct,
    DENSE_RANK() OVER (
        ORDER BY observed_listings DESC
    ) AS sample_count_rank
FROM platform_counts
ORDER BY observed_listings DESC, platform_name;


-- SQL-003: Event category distribution

SELECT
    category,
    COUNT(*) AS observed_listings,
    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS sample_share_pct
FROM v_events
GROUP BY category
ORDER BY observed_listings DESC, category;


-- SQL-004: Geographic distribution

SELECT
    city,
    COUNT(*) AS observed_listings,
    COUNT(DISTINCT platform_id) AS observed_platforms,
    COUNT(DISTINCT category) AS observed_categories
FROM v_events
GROUP BY city
ORDER BY observed_listings DESC, city;


-- SQL-005: Historical listing coverage

SELECT
    event_year,
    COUNT(*) AS observed_listings,
    COUNT(DISTINCT platform_id) AS observed_platforms
FROM v_events
WHERE date_review_required = 'N'
GROUP BY event_year
ORDER BY event_year;


-- SQL-006: Monthly event listing distribution

SELECT
    DATE_TRUNC('month', event_date)::date AS event_month,
    COUNT(*) AS observed_listings,
    COUNT(DISTINCT platform_id) AS observed_platforms
FROM v_events
WHERE date_review_required = 'N'
GROUP BY DATE_TRUNC('month', event_date)
ORDER BY event_month;


-- SQL-007: Platform and category portfolio

SELECT
    platform_name,
    category,
    COUNT(*) AS observed_listings,
    ROUND(
        100.0 * COUNT(*)
        / NULLIF(
            SUM(COUNT(*)) OVER (
                PARTITION BY platform_name
            ),
            0
        ),
        2
    ) AS platform_sample_category_share_pct
FROM v_events
WHERE platform_review_required = 'N'
GROUP BY platform_name, category
ORDER BY platform_name, observed_listings DESC, category;


-- SQL-008: Platform geographic coverage

SELECT
    platform_name,
    city,
    COUNT(*) AS observed_listings
FROM v_events
WHERE platform_review_required = 'N'
GROUP BY platform_name, city
ORDER BY platform_name, observed_listings DESC, city;


-- SQL-009: Event outcome classification

SELECT
    event_status,
    COUNT(*) AS observed_listings,
    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS sample_share_pct
FROM v_events
GROUP BY event_status
ORDER BY observed_listings DESC, event_status;


-- SQL-010: Event source quality and review flags

SELECT
    event_id,
    event_name,
    platform_name,
    event_date,
    date_review_required,
    venue_review_required,
    platform_review_required,
    duplicate_review_required
FROM v_events
WHERE review_required = 'Y'
ORDER BY event_id;


-- SQL-011: Platform-wise pricing coverage

WITH event_prices AS (
    SELECT
        event_id,
        COUNT(*) AS tier_count
    FROM ticketing.ticket_tiers
    GROUP BY event_id
)
SELECT
    e.platform_name,
    COUNT(*) AS eligible_event_listings,
    COUNT(ep.event_id) AS events_with_prices,
    COUNT(*) - COUNT(ep.event_id) AS events_without_prices,
    COALESCE(SUM(ep.tier_count), 0) AS ticket_tiers,
    ROUND(
        100.0 * COUNT(ep.event_id)
        / NULLIF(COUNT(*), 0),
        2
    ) AS pricing_coverage_pct
FROM v_events e
LEFT JOIN event_prices ep
    ON e.event_id = ep.event_id
WHERE e.platform_review_required = 'N'
GROUP BY e.platform_name
ORDER BY pricing_coverage_pct DESC, e.platform_name;


-- SQL-012: Descriptive statistics for listed offerings

SELECT
    price_basis,
    offering_kind,
    COUNT(*) AS observations,
    MIN(price_bdt) AS minimum_bdt,
    MAX(price_bdt) AS maximum_bdt,
    ROUND(AVG(price_bdt), 2) AS mean_bdt,
    ROUND(
        PERCENTILE_CONT(0.5)
        WITHIN GROUP (ORDER BY price_bdt)::numeric,
        2
    ) AS median_bdt,
    ROUND(STDDEV_SAMP(price_bdt), 2) AS standard_deviation_bdt,
    ROUND((
        PERCENTILE_CONT(0.75)
        WITHIN GROUP (ORDER BY price_bdt)
        -
        PERCENTILE_CONT(0.25)
        WITHIN GROUP (ORDER BY price_bdt)
    )::numeric, 2) AS iqr_bdt
FROM v_prices
GROUP BY price_basis, offering_kind
ORDER BY price_basis, offering_kind;


-- SQL-013: Individual admission candidate prices by category

SELECT
    category,
    price_basis,
    COUNT(*) AS tier_observations,
    COUNT(DISTINCT event_id) AS contributing_events,
    MIN(price_bdt) AS minimum_bdt,
    ROUND(AVG(price_bdt), 2) AS mean_bdt,
    ROUND(
        PERCENTILE_CONT(0.5)
        WITHIN GROUP (ORDER BY price_bdt)::numeric,
        2
    ) AS median_bdt,
    MAX(price_bdt) AS maximum_bdt
FROM v_prices
WHERE individual_comparison_candidate = 'Y'
  AND price_bdt > 0
GROUP BY category, price_basis
ORDER BY category, price_basis;


-- SQL-014: Individual admission candidate prices by platform

SELECT
    platform_name,
    price_basis,
    COUNT(*) AS tier_observations,
    COUNT(DISTINCT event_id) AS contributing_events,
    ROUND(AVG(price_bdt), 2) AS mean_bdt,
    ROUND(
        PERCENTILE_CONT(0.5)
        WITHIN GROUP (ORDER BY price_bdt)::numeric,
        2
    ) AS median_bdt
FROM v_prices
WHERE individual_comparison_candidate = 'Y'
  AND platform_review_required = 'N'
  AND price_bdt > 0
GROUP BY platform_name, price_basis
ORDER BY platform_name, price_basis;


-- SQL-015: Individual admission candidate prices by city

SELECT
    city,
    price_basis,
    COUNT(*) AS tier_observations,
    COUNT(DISTINCT event_id) AS contributing_events,
    ROUND(
        PERCENTILE_CONT(0.5)
        WITHIN GROUP (ORDER BY price_bdt)::numeric,
        2
    ) AS median_bdt
FROM v_prices
WHERE individual_comparison_candidate = 'Y'
  AND price_bdt > 0
GROUP BY city, price_basis
ORDER BY city, price_basis;


-- SQL-016: Ticket tier type distribution

SELECT
    tier_type,
    offering_kind,
    price_basis,
    COUNT(*) AS ticket_tiers,
    MIN(price_bdt) AS minimum_bdt,
    MAX(price_bdt) AS maximum_bdt,
    ROUND(AVG(price_bdt), 2) AS mean_bdt
FROM v_prices
GROUP BY tier_type, offering_kind, price_basis
ORDER BY tier_type, offering_kind, price_basis;


-- SQL-017: Within-event advertised price ranges

SELECT
    event_id,
    event_name,
    platform_name,
    COUNT(*) AS ticket_offerings,
    MIN(price_bdt) AS lowest_listed_offering_bdt,
    MAX(price_bdt) AS highest_listed_offering_bdt,
    MAX(price_bdt) - MIN(price_bdt) AS listed_price_spread_bdt
FROM v_prices
GROUP BY event_id, event_name, platform_name
ORDER BY listed_price_spread_bdt DESC, event_id;


-- SQL-018: Individual admission candidate price differentiation

SELECT
    event_id,
    event_name,
    price_basis,
    COUNT(*) AS individual_tiers,
    MIN(price_bdt) AS minimum_bdt,
    MAX(price_bdt) AS maximum_bdt,
    MAX(price_bdt) - MIN(price_bdt) AS price_difference_bdt,
    ROUND(
        MAX(price_bdt)::numeric / NULLIF(MIN(price_bdt), 0),
        2
    ) AS maximum_to_minimum_ratio
FROM v_prices
WHERE individual_comparison_candidate = 'Y'
  AND price_bdt > 0
GROUP BY event_id, event_name, price_basis
HAVING COUNT(*) >= 2
ORDER BY price_difference_bdt DESC, event_id;


-- SQL-019: Early-bird and general price gap candidates

WITH early_bird AS (
    SELECT
        event_id,
        price_basis,
        MIN(price_bdt) AS early_bird_price
    FROM v_prices
    WHERE tier_type = 'Early Bird'
      AND individual_comparison_candidate = 'Y'
      AND price_bdt > 0
    GROUP BY event_id, price_basis
),
general AS (
    SELECT
        event_id,
        price_basis,
        MIN(price_bdt) AS general_price
    FROM v_prices
    WHERE tier_type = 'General'
      AND individual_comparison_candidate = 'Y'
      AND price_bdt > 0
    GROUP BY event_id, price_basis
)
SELECT
    e.event_id,
    e.event_name,
    a.price_basis,
    a.early_bird_price,
    g.general_price,
    g.general_price - a.early_bird_price AS observed_price_gap_bdt,
    ROUND(
        100.0 * (g.general_price - a.early_bird_price)
        / NULLIF(g.general_price, 0),
        2
    ) AS observed_price_gap_pct,
    'Benefit equivalence requires manual review' AS interpretation
FROM early_bird a
JOIN general g
    ON a.event_id = g.event_id
   AND a.price_basis = g.price_basis
JOIN v_events e
    ON a.event_id = e.event_id
ORDER BY observed_price_gap_pct DESC, e.event_id;


-- SQL-020: Group ticket per-person pricing

SELECT
    tier_id,
    event_id,
    event_name,
    tier_name,
    group_size,
    price_basis,
    price_bdt AS group_listed_price_bdt,
    listed_price_per_person_bdt
FROM v_prices
WHERE offering_kind = 'Group or Promotional Bundle'
  AND group_size > 1
ORDER BY event_id, tier_id;


-- SQL-021: Documented ticket service fees

SELECT
    tier_id,
    event_name,
    platform_name,
    tier_name,
    price_bdt AS base_price_bdt,
    service_fee_bdt,
    price_plus_documented_fee_bdt,
    service_fee_pct
FROM v_prices
WHERE service_fee_bdt IS NOT NULL
  AND price_basis = 'Base'
ORDER BY event_id, price_bdt DESC, tier_id;


-- SQL-022: Service fee distribution by platform

SELECT
    platform_name,
    COUNT(*) AS fee_documented_tiers,
    COUNT(DISTINCT event_id) AS contributing_events,
    MIN(service_fee_bdt) AS minimum_fee_bdt,
    MAX(service_fee_bdt) AS maximum_fee_bdt,
    ROUND(AVG(service_fee_bdt), 2) AS mean_fee_bdt,
    ROUND(AVG(service_fee_pct), 2) AS mean_observed_fee_pct
FROM v_prices
WHERE service_fee_bdt IS NOT NULL
  AND price_basis = 'Base'
  AND platform_review_required = 'N'
GROUP BY platform_name
ORDER BY platform_name;


-- SQL-023: Explicitly free listed offerings

SELECT
    event_id,
    event_name,
    platform_name,
    tier_name,
    category,
    price_bdt
FROM v_prices
WHERE price_bdt = 0
ORDER BY event_id, tier_id;


-- SQL-024: Published ticket availability status

SELECT
    platform_name,
    sold_out,
    COUNT(*) AS tier_observations
FROM v_prices
WHERE platform_review_required = 'N'
GROUP BY platform_name, sold_out
ORDER BY platform_name, sold_out;


-- SQL-025: Reported incident distribution by issue type

SELECT
    issue_type,
    COUNT(*) AS incident_records,
    ROUND(
        100.0 * COUNT(*)
        / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS collected_incident_share_pct,
    DENSE_RANK() OVER (
        ORDER BY COUNT(*) DESC
    ) AS observed_frequency_rank
FROM v_incidents
GROUP BY issue_type
ORDER BY incident_records DESC, issue_type;


-- SQL-026: Incident reporting year distribution

SELECT
    reporting_year,
    COUNT(*) AS incident_records,
    COUNT(*) FILTER (
        WHERE verification_status = 'Alleged'
    ) AS alleged_records,
    COUNT(*) FILTER (
        WHERE verification_status = 'Confirmed'
    ) AS confirmed_records
FROM v_incidents
GROUP BY reporting_year
ORDER BY reporting_year;


-- SQL-027: Analyst-assigned incident severity

WITH severity_domain(severity, sort_order) AS (
    VALUES
        ('Critical', 1),
        ('High', 2),
        ('Medium', 3),
        ('Low', 4)
)
SELECT
    d.severity,
    COUNT(i.incident_id) AS incident_records
FROM severity_domain d
LEFT JOIN v_incidents i
    ON d.severity = i.severity
GROUP BY d.severity, d.sort_order
ORDER BY d.sort_order;


-- SQL-028: Incident verification status

SELECT
    verification_status,
    COUNT(*) AS incident_records
FROM v_incidents
GROUP BY verification_status
ORDER BY verification_status;


-- SQL-029: Incident platform association

SELECT
    reported_platform,
    CASE
        WHEN platform_id IS NOT NULL
        THEN 'Registered platform association'
        WHEN reported_platform = 'Unknown'
        THEN 'Association not established'
        ELSE 'External named party'
    END AS association_type,
    COUNT(*) AS associated_incident_records,
    'Association does not establish responsibility'
        AS interpretation
FROM v_incidents
GROUP BY reported_platform, association_type
ORDER BY associated_incident_records DESC, reported_platform;


-- SQL-030: Incident date completeness and reporting lag

SELECT
    COUNT(*) AS total_incidents,
    COUNT(incident_date) AS known_incident_dates,
    COUNT(*) - COUNT(incident_date) AS missing_incident_dates,
    ROUND(
        100.0 * COUNT(incident_date)
        / NULLIF(COUNT(*), 0),
        2
    ) AS exact_date_completeness_pct,
    ROUND(AVG(reporting_lag_days), 2) AS mean_reporting_lag_days,
    MAX(reporting_lag_days) AS maximum_reporting_lag_days
FROM v_incidents;


-- SQL-031: Competitor feature matrix

SELECT
    f.feature,
    MAX(f.available) FILTER (
        WHERE p.platform_name = 'Quicket'
    ) AS quicket,
    MAX(f.available) FILTER (
        WHERE p.platform_name = 'Tickify'
    ) AS tickify,
    MAX(f.available) FILTER (
        WHERE p.platform_name = 'Ticket Tomorrow'
    ) AS ticket_tomorrow,
    MAX(f.available) FILTER (
        WHERE p.platform_name = 'Tickyto'
    ) AS tickyto,
    MAX(f.available) FILTER (
        WHERE p.platform_name = 'Shohoz'
    ) AS shohoz
FROM ticketing.platform_features f
JOIN ticketing.platforms p
    ON f.platform_id = p.platform_id
GROUP BY f.feature
ORDER BY f.feature;


-- SQL-032: Documented feature coverage by platform

SELECT
    p.platform_name,
    COUNT(*) AS assessed_features,
    COUNT(*) FILTER (
        WHERE f.available = 'Y'
    ) AS documented_available,
    COUNT(*) FILTER (
        WHERE f.available = 'N'
    ) AS documented_unavailable,
    COUNT(*) FILTER (
        WHERE f.available = 'Unknown'
    ) AS unknown_features,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE f.available = 'Y'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS documented_feature_coverage_pct,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE f.available IN ('Y', 'N')
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS evidence_completeness_pct
FROM ticketing.platform_features f
JOIN ticketing.platforms p
    ON f.platform_id = p.platform_id
GROUP BY p.platform_name
ORDER BY documented_feature_coverage_pct DESC, p.platform_name;


-- SQL-033: Cross-platform feature evidence gaps

SELECT
    feature,
    COUNT(*) AS platforms_assessed,
    COUNT(*) FILTER (
        WHERE available = 'Y'
    ) AS documented_available,
    COUNT(*) FILTER (
        WHERE available = 'N'
    ) AS documented_unavailable,
    COUNT(*) FILTER (
        WHERE available = 'Unknown'
    ) AS unknown_assessments
FROM ticketing.platform_features
GROUP BY feature
ORDER BY unknown_assessments DESC, feature;


-- SQL-034: Feature applicability breakdown

SELECT
    p.platform_name,
    f.applicability,
    f.available,
    COUNT(*) AS feature_assessments
FROM ticketing.platform_features f
JOIN ticketing.platforms p
    ON f.platform_id = p.platform_id
GROUP BY p.platform_name, f.applicability, f.available
ORDER BY p.platform_name, f.applicability, f.available;


-- SQL-035: Evidence-linked product opportunity hypotheses

WITH opportunities(issue_type, proposed_capability) AS (
    VALUES
        ('Data Breach', 'Security and access control'),
        ('Refund Dispute', 'Refund status tracking'),
        ('Black Market', 'Controlled ticket transfer'),
        ('Fake Tickets', 'Secure ticket validation'),
        ('Cancellation / Postponement', 'Cancellation management'),
        ('Ticket Scam', 'Official ticket verification'),
        ('Cyberattack / Outage', 'Resilient checkout and virtual queue'),
        ('Gatecrashing / Security', 'Duplicate-entry prevention'),
        ('Other', 'Transparent pricing and customer communication')
)
SELECT
    o.issue_type,
    o.proposed_capability,
    COUNT(i.incident_id) AS supporting_incident_records,
    COUNT(i.incident_id) FILTER (
        WHERE i.severity IN ('High', 'Critical')
    ) AS high_or_critical_records,
    'Product hypothesis; effectiveness not evaluated'
        AS interpretation
FROM opportunities o
LEFT JOIN v_incidents i
    ON o.issue_type = i.issue_type
GROUP BY o.issue_type, o.proposed_capability
ORDER BY supporting_incident_records DESC, o.issue_type;


-- SQL-036: Customer review rating metrics

SELECT
    COUNT(*) AS eligible_rated_reviews,
    ROUND(AVG(rating), 2) AS average_rating,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE rating <= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS low_rating_share_pct,
    CASE
        WHEN COUNT(*) = 0
        THEN 'N/A - No eligible rated reviews'
        ELSE 'Available'
    END AS metric_status
FROM ticketing.reviews
WHERE relevance_status = 'Relevant'
  AND rating BETWEEN 1 AND 5;


-- SQL-037: Reviewed complaint theme frequency

SELECT
    t.theme_id,
    t.theme_name,
    COUNT(DISTINCT r.review_id) AS relevant_review_count
FROM ticketing.review_themes rt
JOIN ticketing.themes t
    ON rt.theme_id = t.theme_id
JOIN ticketing.reviews r
    ON rt.review_id = r.review_id
WHERE r.relevance_status = 'Relevant'
  AND rt.validation_status = 'Reviewed'
GROUP BY t.theme_id, t.theme_name
ORDER BY relevant_review_count DESC, t.theme_id;


-- SQL-038: Record-level source traceability

SELECT
    dataset_name,
    COUNT(*) AS total_records,
    COUNT(*) FILTER (
        WHERE source_traceable
    ) AS traceable_records,
    COUNT(*) FILTER (
        WHERE has_verified_evidence
    ) AS records_with_any_verified_primary_evidence,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE source_traceable
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS source_traceability_pct
FROM v_record_traceability
GROUP BY dataset_name
ORDER BY dataset_name;


-- SQL-039: Source verification completeness

SELECT
    source_type,
    verification_status,
    COALESCE(retrieval_status, 'Not Established')
        AS retrieval_status,
    COUNT(*) AS sources,
    COUNT(*) FILTER (
        WHERE content_hash IS NOT NULL
    ) AS sources_with_content_hash
FROM ticketing.sources
GROUP BY
    source_type,
    verification_status,
    COALESCE(retrieval_status, 'Not Established')
ORDER BY source_type, verification_status, retrieval_status;


-- SQL-040: Master KPI scorecard

WITH event_metrics AS (
    SELECT
        COUNT(*)::numeric AS event_count,
        COUNT(DISTINCT platform_id)::numeric AS platform_count
    FROM ticketing.events
),
price_metrics AS (
    SELECT
        COUNT(*)::numeric AS tier_count,
        COUNT(DISTINCT event_id)::numeric AS priced_events,
        ROUND(AVG(price_bdt), 2) AS mean_price,
        ROUND(
            PERCENTILE_CONT(0.5)
            WITHIN GROUP (ORDER BY price_bdt)::numeric,
            2
        ) AS median_price,
        ROUND((
            PERCENTILE_CONT(0.75)
            WITHIN GROUP (ORDER BY price_bdt)
            -
            PERCENTILE_CONT(0.25)
            WITHIN GROUP (ORDER BY price_bdt)
        )::numeric, 2) AS price_iqr
    FROM ticketing.ticket_tiers
),
feature_metrics AS (
    SELECT
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE available = 'Y'
            ) / NULLIF(COUNT(*), 0),
            2
        ) AS feature_coverage,
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE available IN ('Y', 'N')
            ) / NULLIF(COUNT(*), 0),
            2
        ) AS evidence_completeness
    FROM ticketing.platform_features
),
review_metrics AS (
    SELECT
        COUNT(*) AS review_count,
        ROUND(AVG(rating), 2) AS average_rating,
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE rating <= 2
            ) / NULLIF(COUNT(*), 0),
            2
        ) AS low_rating_share
    FROM ticketing.reviews
    WHERE relevance_status = 'Relevant'
      AND rating BETWEEN 1 AND 5
),
trace_metrics AS (
    SELECT
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE source_traceable
            ) / NULLIF(COUNT(*), 0),
            2
        ) AS traceability_rate
    FROM v_record_traceability
),
theme_metrics AS (
    SELECT COUNT(*) AS reviewed_theme_links
    FROM ticketing.review_themes rt
    JOIN ticketing.reviews r
        ON rt.review_id = r.review_id
    WHERE r.relevance_status = 'Relevant'
      AND rt.validation_status = 'Reviewed'
)
SELECT k.*
FROM event_metrics e
CROSS JOIN price_metrics p
CROSS JOIN feature_metrics f
CROSS JOIN review_metrics r
CROSS JOIN trace_metrics t
CROSS JOIN theme_metrics m
CROSS JOIN LATERAL (
    VALUES
        (
            'KPI-001', 'Observed Events',
            e.event_count, 'Count',
            'Available',
            'Platform-specific listings, not unique completed events'
        ),
        (
            'KPI-002', 'Observed Platforms',
            e.platform_count, 'Count',
            'Available',
            'Distinct platforms represented in event listings'
        ),
        (
            'KPI-003', 'Ticket Tier Count',
            p.tier_count, 'Count',
            'Available',
            'Published ticket and registration offerings'
        ),
        (
            'KPI-004', 'Median Listed Price',
            p.median_price, 'BDT',
            CASE WHEN p.tier_count = 0 THEN 'N/A' ELSE 'Available' END,
            'All collected offerings; mixed scope and fee basis'
        ),
        (
            'KPI-005', 'Mean Listed Price',
            p.mean_price, 'BDT',
            CASE WHEN p.tier_count = 0 THEN 'N/A' ELSE 'Available' END,
            'All collected offerings; not mean transaction value'
        ),
        (
            'KPI-006', 'Event Pricing Coverage',
            ROUND(
                100.0 * p.priced_events
                / NULLIF(e.event_count, 0),
                2
            ), 'Percent',
            CASE WHEN e.event_count = 0 THEN 'N/A' ELSE 'Available' END,
            'Priced event listings divided by all collected listings'
        ),
        (
            'KPI-007', 'Price Interquartile Range',
            p.price_iqr, 'BDT',
            CASE WHEN p.tier_count = 0 THEN 'N/A' ELSE 'Available' END,
            '75th percentile minus 25th percentile of listed offerings'
        ),
        (
            'KPI-008', 'Reported Incident Count',
            (SELECT COUNT(*)::numeric FROM ticketing.incidents),
            'Count', 'Available',
            'Collected reported or alleged incident records'
        ),
        (
            'KPI-009', 'Documented Feature Coverage',
            f.feature_coverage, 'Percent',
            CASE WHEN f.feature_coverage IS NULL THEN 'N/A' ELSE 'Available' END,
            'Documented Y assessments divided by all assessments'
        ),
        (
            'KPI-010', 'Feature Evidence Completeness',
            f.evidence_completeness, 'Percent',
            CASE WHEN f.evidence_completeness IS NULL THEN 'N/A' ELSE 'Available' END,
            'Y and N assessments divided by all assessments'
        ),
        (
            'KPI-011', 'Average Review Rating',
            r.average_rating, 'Stars',
            CASE WHEN r.review_count = 0 THEN 'N/A' ELSE 'Available' END,
            'Relevant rated reviews only'
        ),
        (
            'KPI-012', 'Low Rating Share',
            r.low_rating_share, 'Percent',
            CASE WHEN r.review_count = 0 THEN 'N/A' ELSE 'Available' END,
            'Relevant rated reviews with ratings of one or two stars'
        ),
        (
            'KPI-013', 'Complaint Theme Frequency',
            NULL::numeric, 'Count per theme',
            CASE
                WHEN m.reviewed_theme_links = 0 THEN 'N/A'
                ELSE 'See SQL-037'
            END,
            'Distinct relevant reviews per reviewed theme; not a scalar KPI'
        ),
        (
            'KPI-014', 'Source Traceability Rate',
            t.traceability_rate, 'Percent',
            CASE WHEN t.traceability_rate IS NULL THEN 'N/A' ELSE 'Available' END,
            'Records with a linked primary source and field evidence'
        )
) AS k(
    kpi_id,
    kpi_name,
    metric_value,
    unit,
    status,
    interpretation
)
ORDER BY k.kpi_id;
