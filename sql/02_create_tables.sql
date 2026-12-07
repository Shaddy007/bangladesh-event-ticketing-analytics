CREATE SCHEMA ticketing;

-- ============================================================
-- 1. Sources
-- ============================================================

CREATE TABLE ticketing.sources (
    source_id VARCHAR(20) PRIMARY KEY,
    source_url TEXT NOT NULL CHECK (source_url ~ '^https?://'),
    source_type TEXT NOT NULL CHECK (
        source_type IN (
            'Event Listing',
            'Platform Documentation',
            'News Article',
            'App Store',
            'Organizer Announcement'
        )
    ),
    publisher TEXT NOT NULL,
    published_date DATE,
    accessed_at TIMESTAMPTZ NOT NULL,
    retrieval_status TEXT NOT NULL CHECK (
        retrieval_status IN (
            'Accessible', 'Restricted', 'Unavailable'
        )
    ),
    verification_status TEXT NOT NULL CHECK (
        verification_status IN (
            'Verified', 'Pending', 'Rejected'
        )
    ),
    snapshot_path TEXT,
    content_hash VARCHAR(64) CHECK (
        content_hash ~ '^[0-9a-fA-F]{64}$'
    ),
    notes TEXT,
    UNIQUE (source_url, accessed_at)
);

-- ============================================================
-- 2. Platforms
-- ============================================================

CREATE TABLE ticketing.platforms (
    platform_id VARCHAR(20) PRIMARY KEY,
    platform_name TEXT NOT NULL UNIQUE,
    official_url TEXT NOT NULL CHECK (official_url ~ '^https?://'),
    source_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.sources(source_id),
    date_verified DATE NOT NULL
);

-- ============================================================
-- 3. Events
-- ============================================================

CREATE TABLE ticketing.events (
    event_id VARCHAR(20) PRIMARY KEY,
    platform_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.platforms(platform_id),
    event_group_id VARCHAR(20),
    event_name TEXT NOT NULL,
    category TEXT NOT NULL CHECK (
        category IN (
            'Concert',
            'Comedy',
            'Tech & Business',
            'Sports',
            'Theater & Culture',
            'Festival',
            'Other'
        )
    ),
    city TEXT NOT NULL,
    venue TEXT,
    event_date DATE NOT NULL CHECK (
        event_date BETWEEN DATE '2023-01-01' AND DATE '2026-12-31'
    ),
    event_status TEXT NOT NULL DEFAULT 'Unknown' CHECK (
        event_status IN (
            'Scheduled',
            'Completed',
            'Cancelled',
            'Postponed',
            'Unknown'
        )
    ),
    date_collected DATE NOT NULL,
    source_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.sources(source_id)
);

-- ============================================================
-- 4. Ticket Tiers
-- ============================================================

CREATE TABLE ticketing.ticket_tiers (
    tier_id VARCHAR(20) PRIMARY KEY,
    event_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.events(event_id),
    tier_name TEXT NOT NULL,
    tier_type TEXT NOT NULL CHECK (
        tier_type IN (
            'Early Bird',
            'Student',
            'General',
            'VIP',
            'VVIP',
            'Group',
            'Other'
        )
    ),
    price_bdt INTEGER NOT NULL CHECK (price_bdt >= 0),
    price_basis TEXT NOT NULL DEFAULT 'Unknown' CHECK (
        price_basis IN ('Base', 'Fee Inclusive', 'Unknown')
    ),
    service_fee_bdt NUMERIC(12,2) CHECK (
        service_fee_bdt >= 0
    ),
    group_size INTEGER CHECK (group_size > 0),
    sold_out TEXT NOT NULL DEFAULT 'Unknown' CHECK (
        sold_out IN ('Y', 'N', 'Unknown')
    ),
    date_collected DATE NOT NULL,
    source_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.sources(source_id)
);

-- ============================================================
-- 5. Incidents
-- ============================================================

CREATE TABLE ticketing.incidents (
    incident_id VARCHAR(20) PRIMARY KEY,
    incident_date DATE,
    reported_on DATE,
    platform_id VARCHAR(20)
        REFERENCES ticketing.platforms(platform_id),
    event_name TEXT,
    issue_type TEXT NOT NULL CHECK (
        issue_type IN (
            'Data Breach',
            'Refund Dispute',
            'Black Market',
            'Fake Tickets',
            'Cancellation / Postponement',
            'Ticket Scam',
            'Cyberattack / Outage',
            'Gatecrashing / Security',
            'Other'
        )
    ),
    description TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (
        severity IN ('Low', 'Medium', 'High', 'Critical')
    ),
    verification_status TEXT NOT NULL CHECK (
        verification_status IN (
            'Reported', 'Alleged', 'Confirmed'
        )
    ),
    source_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.sources(source_id),
    CHECK (
        incident_date IS NOT NULL OR reported_on IS NOT NULL
    ),
    CHECK (
        incident_date BETWEEN DATE '2022-01-01' AND DATE '2026-12-31'
    )
);

-- ============================================================
-- 6. Platform Features
-- ============================================================

CREATE TABLE ticketing.platform_features (
    platform_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.platforms(platform_id),
    feature TEXT NOT NULL CHECK (
        feature IN (
            'bKash Payment',
            'Nagad Payment',
            'Card Payment (SSLCommerz)',
            'Interactive Seat Map',
            'QR Code E-Ticket',
            'Guest Checkout (No Login)',
            'Dedicated Buyer Mobile App',
            'Gate Scanner App',
            'In-App Refund Workflow',
            'Ticket Transferability',
            'Mandatory Photo ID Policy',
            '2FA / Account Security'
        )
    ),
    available TEXT NOT NULL CHECK (
        available IN ('Y', 'N', 'Unknown')
    ),
    applicability TEXT NOT NULL DEFAULT 'Unknown' CHECK (
        applicability IN (
            'Platform-wide', 'Conditional', 'Unknown'
        )
    ),
    source_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.sources(source_id),
    date_checked DATE NOT NULL,
    notes TEXT,
    PRIMARY KEY (platform_id, feature)
);

-- ============================================================
-- 7. Customer Reviews
-- ============================================================

CREATE TABLE ticketing.reviews (
    review_id VARCHAR(64) PRIMARY KEY,
    platform_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.platforms(platform_id),
    app_package_id TEXT NOT NULL,
    review_date DATE,
    review_text TEXT,
    rating SMALLINT NOT NULL CHECK (
        rating BETWEEN 1 AND 5
    ),
    language TEXT NOT NULL CHECK (
        language IN (
            'English', 'Bangla', 'Banglish', 'Other', 'Unknown'
        )
    ),
    relevance_status TEXT NOT NULL CHECK (
        relevance_status IN (
            'Relevant', 'Irrelevant', 'Uncertain'
        )
    ),
    date_collected DATE NOT NULL,
    source_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.sources(source_id)
);

-- ============================================================
-- 8. Complaint Themes
-- ============================================================

CREATE TABLE ticketing.themes (
    theme_id VARCHAR(20) PRIMARY KEY,
    theme_name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL
);

-- ============================================================
-- 9. Review-Theme Bridge
-- ============================================================

CREATE TABLE ticketing.review_themes (
    review_id VARCHAR(64) NOT NULL
        REFERENCES ticketing.reviews(review_id),
    theme_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.themes(theme_id),
    classification_method TEXT NOT NULL CHECK (
        classification_method IN (
            'Manual', 'Rule Based', 'Model Assisted'
        )
    ),
    validation_status TEXT NOT NULL CHECK (
        validation_status IN (
            'Pending', 'Reviewed', 'Rejected'
        )
    ),
    PRIMARY KEY (review_id, theme_id)
);

-- ============================================================
-- 10. Field-Level Evidence
-- ============================================================

CREATE TABLE ticketing.evidence (
    evidence_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset_name TEXT NOT NULL CHECK (
        dataset_name IN (
            'platforms',
            'events',
            'ticket_tiers',
            'incidents',
            'platform_features',
            'reviews',
            'themes',
            'review_themes'
        )
    ),
    record_id TEXT NOT NULL,
    field_name TEXT NOT NULL,
    source_id VARCHAR(20) NOT NULL
        REFERENCES ticketing.sources(source_id),
    evidence_locator TEXT,
    observed_value TEXT,
    verification_status TEXT NOT NULL CHECK (
        verification_status IN (
            'Verified', 'Pending', 'Rejected', 'Inconclusive'
        )
    ),
    checked_at TIMESTAMPTZ NOT NULL,
    notes TEXT
);

-- ============================================================
-- Analytical Indexes
-- ============================================================

CREATE INDEX idx_events_platform
    ON ticketing.events(platform_id);

CREATE INDEX idx_events_date
    ON ticketing.events(event_date);

CREATE INDEX idx_events_category
    ON ticketing.events(category);

CREATE INDEX idx_events_city
    ON ticketing.events(city);

CREATE INDEX idx_events_group
    ON ticketing.events(event_group_id);

CREATE INDEX idx_ticket_tiers_event
    ON ticketing.ticket_tiers(event_id);

CREATE INDEX idx_ticket_tiers_type
    ON ticketing.ticket_tiers(tier_type);

CREATE INDEX idx_incidents_platform
    ON ticketing.incidents(platform_id);

CREATE INDEX idx_incidents_date
    ON ticketing.incidents(incident_date);

CREATE INDEX idx_incidents_issue_type
    ON ticketing.incidents(issue_type);

CREATE INDEX idx_reviews_platform
    ON ticketing.reviews(platform_id);

CREATE INDEX idx_reviews_date
    ON ticketing.reviews(review_date);

CREATE INDEX idx_reviews_rating
    ON ticketing.reviews(rating);

CREATE INDEX idx_review_themes_theme
    ON ticketing.review_themes(theme_id);

CREATE INDEX idx_evidence_record
    ON ticketing.evidence(dataset_name, record_id);

CREATE INDEX idx_evidence_source
    ON ticketing.evidence(source_id);
