CREATE TEMP VIEW v_events AS
SELECT
    e.*,
    p.platform_name,
    EXTRACT(YEAR FROM e.event_date)::integer AS event_year,
    EXTRACT(MONTH FROM e.event_date)::integer AS event_month,
    c.date_review_required,
    c.venue_review_required,
    c.platform_review_required,
    c.duplicate_review_required,
    c.review_required
FROM ticketing.events e
JOIN ticketing.platforms p
    ON e.platform_id = p.platform_id
JOIN pg_temp.event_context c
    ON e.event_id = c.event_id;


CREATE TEMP VIEW v_prices AS
SELECT
    t.*,
    e.event_name,
    e.platform_name,
    e.category,
    e.city,
    e.event_date,
    e.event_status,
    e.date_review_required,
    e.platform_review_required,
    c.offering_kind,
    c.individual_comparison_candidate,
    CASE
        WHEN t.service_fee_bdt IS NOT NULL
             AND t.price_basis = 'Base'
        THEN t.price_bdt + t.service_fee_bdt
    END AS price_plus_documented_fee_bdt,
    CASE
        WHEN t.group_size > 0
             AND c.offering_kind IN (
                 'Individual Admission',
                 'Group or Promotional Bundle'
             )
        THEN ROUND(t.price_bdt::numeric / t.group_size, 2)
    END AS listed_price_per_person_bdt,
    CASE
        WHEN t.price_bdt > 0
             AND t.service_fee_bdt IS NOT NULL
             AND t.price_basis = 'Base'
        THEN ROUND(
            100.0 * t.service_fee_bdt / t.price_bdt, 2
        )
    END AS service_fee_pct
FROM ticketing.ticket_tiers t
JOIN v_events e
    ON t.event_id = e.event_id
JOIN pg_temp.price_context c
    ON t.tier_id = c.tier_id;


CREATE TEMP VIEW v_incidents AS
SELECT
    i.*,
    p.platform_name AS registered_platform,
    c.reported_platform,
    c.platform_role,
    EXTRACT(YEAR FROM i.reported_on)::integer AS reporting_year,
    CASE
        WHEN i.incident_date IS NOT NULL
        THEN i.reported_on - i.incident_date
    END AS reporting_lag_days
FROM ticketing.incidents i
LEFT JOIN ticketing.platforms p
    ON i.platform_id = p.platform_id
JOIN pg_temp.incident_context c
    ON i.incident_id = c.incident_id;


CREATE TEMP VIEW v_record_traceability AS
WITH records AS (
    SELECT
        'platforms'::text AS dataset_name,
        platform_id::text AS record_id,
        source_id
    FROM ticketing.platforms

    UNION ALL

    SELECT 'events', event_id, source_id
    FROM ticketing.events

    UNION ALL

    SELECT 'ticket_tiers', tier_id, source_id
    FROM ticketing.ticket_tiers

    UNION ALL

    SELECT 'incidents', incident_id, source_id
    FROM ticketing.incidents

    UNION ALL

    SELECT
        'platform_features',
        platform_id || '::' || feature,
        source_id
    FROM ticketing.platform_features

    UNION ALL

    SELECT 'reviews', review_id, source_id
    FROM ticketing.reviews
)
SELECT
    r.*,
    s.source_url,
    s.verification_status AS source_verification_status,
    (
        s.source_id IS NOT NULL
        AND EXISTS (
            SELECT 1
            FROM ticketing.evidence e
            WHERE e.dataset_name = r.dataset_name
              AND e.record_id = r.record_id
              AND e.source_id = r.source_id
        )
    ) AS source_traceable,
    EXISTS (
        SELECT 1
        FROM ticketing.evidence e
        WHERE e.dataset_name = r.dataset_name
          AND e.record_id = r.record_id
          AND e.source_id = r.source_id
          AND e.verification_status = 'Verified'
    ) AS has_verified_evidence
FROM records r
LEFT JOIN ticketing.sources s
    ON r.source_id = s.source_id;
