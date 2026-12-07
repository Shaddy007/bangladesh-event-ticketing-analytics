# Relational Database Design

## Database Information

- Database: bd_event_ticketing
- Engine: PostgreSQL
- Schema: ticketing
- Design: Normalized relational research database
- Status: Proposed

## Entity Relationship Diagram

```mermaid
erDiagram
    SOURCES ||--o{ PLATFORMS : verifies
    SOURCES ||--o{ EVENTS : supports
    SOURCES ||--o{ TICKET_TIERS : supports
    SOURCES ||--o{ INCIDENTS : reports
    SOURCES ||--o{ PLATFORM_FEATURES : documents
    SOURCES ||--o{ REVIEWS : provides
    SOURCES ||--o{ EVIDENCE : supports

    PLATFORMS ||--o{ EVENTS : lists
    PLATFORMS o|--o{ INCIDENTS : associated_with
    PLATFORMS ||--o{ PLATFORM_FEATURES : assessed_for
    PLATFORMS ||--o{ REVIEWS : receives

    EVENTS ||--o{ TICKET_TIERS : offers

    REVIEWS ||--o{ REVIEW_THEMES : classified_as
    THEMES ||--o{ REVIEW_THEMES : categorizes

    SOURCES {
        varchar source_id PK
        text source_url
        text source_type
        text verification_status
    }

    PLATFORMS {
        varchar platform_id PK
        text platform_name UK
        text official_url
        varchar source_id FK
    }

    EVENTS {
        varchar event_id PK
        varchar platform_id FK
        varchar event_group_id
        text event_name
        text category
        date event_date
        varchar source_id FK
    }

    TICKET_TIERS {
        varchar tier_id PK
        varchar event_id FK
        text tier_name
        integer price_bdt
        text sold_out
        varchar source_id FK
    }

    INCIDENTS {
        varchar incident_id PK
        varchar platform_id FK
        date incident_date
        text issue_type
        text severity
        varchar source_id FK
    }

    PLATFORM_FEATURES {
        varchar platform_id PK,FK
        text feature PK
        text available
        varchar source_id FK
    }

    REVIEWS {
        varchar review_id PK
        varchar platform_id FK
        smallint rating
        text relevance_status
        varchar source_id FK
    }

    THEMES {
        varchar theme_id PK
        text theme_name UK
    }

    REVIEW_THEMES {
        varchar review_id PK,FK
        varchar theme_id PK,FK
        text classification_method
        text validation_status
    }

    EVIDENCE {
        bigint evidence_id PK
        text dataset_name
        text record_id
        text field_name
        varchar source_id FK
        text verification_status
    }
```

## Design Principles

1. Separate reference entities from analytical observations.
2. Preserve the grain of each dataset.
3. Enforce primary and foreign key relationships.
4. Validate categorical domains using database constraints.
5. Preserve missing information without unsupported imputation.
6. Maintain record-level and field-level source provenance.
7. Avoid unnecessary collection of personal information.

## Logical Evidence Relationships

The Evidence table references observations through dataset_name
and record_id.

Because these references can point to different tables, their
integrity is validated by the data quality pipeline rather than
a single PostgreSQL foreign key.

## Analytical Modeling

The normalized PostgreSQL database is the research storage layer.

Power BI will use a separate analytical model with appropriate
fact tables, dimensions and a calendar table.

The final analytical model will be developed after profiling the
actual validated data.

## Join Safety

Events, incidents, reviews and platform features represent
different analytical grains.

Joining these tables directly using platform_id can create
many-to-many combinations and inflated record counts.

Use appropriate pre-aggregation, separate fact tables or
controlled analytical views.

## Schema Validation

The initial schema must be tested within a rollback-only
PostgreSQL transaction before permanent deployment.

Successful schema creation does not establish that any research
data has been collected, verified or loaded.
