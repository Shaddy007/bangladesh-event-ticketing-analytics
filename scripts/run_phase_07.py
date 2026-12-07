import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
OUTPUT = ROOT / "powerbi"
MODEL = OUTPUT / "model"
QUERY = OUTPUT / "power-query"
DAX = OUTPUT / "dax"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def write_text(path, content):
    path.write_text(
        content.strip() + "\n",
        encoding="utf-8",
    )


def main():
    for directory in [OUTPUT, MODEL, QUERY, DAX]:
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    phase03 = read_json(
        REPORTS / "phase_03_etl_report.json"
    )

    phase04 = read_json(
        REPORTS / "sql-analysis" / "phase_04_sql_report.json"
    )

    phase05 = read_json(
        REPORTS / "python-analysis" / "phase_05_python_report.json"
    )

    phase06 = read_json(
        ROOT / "excel" / "phase_06_excel_report.json"
    )

    require(
        phase03["database_reconciled"] is True,
        "Phase 03 is incomplete.",
    )

    require(
        phase04["status"] == "PASS"
        and phase04["queries_passed"] == 40,
        "Phase 04 is incomplete.",
    )

    require(
        phase05["status"] == "PASS"
        and phase05["kpis_reconciled"] == 14,
        "Phase 05 is incomplete.",
    )

    require(
        phase06["status"] == "PASS"
        and phase06["excel_sql_kpis_reconciled"] == 14,
        "Phase 06 is incomplete.",
    )

    frames = {
        name: read_csv(DATA / f"{name}.csv")
        for name in phase04["database_table_counts"]
    }

    for name, expected in phase04[
        "database_table_counts"
    ].items():
        require(
            len(frames[name]) == expected,
            f"Dataset count mismatch: {name}",
        )

    require(
        frames["reviews"].empty,
        "Review measures require updating.",
    )

    # Record-level source traceability.

    mappings = {
        "platforms": "platform_id",
        "events": "event_id",
        "ticket_tiers": "tier_id",
        "incidents": "incident_id",
        "reviews": "review_id",
    }

    parts = []

    for dataset, key in mappings.items():
        frame = frames[dataset][[
            key,
            "source_id",
        ]].rename(
            columns={key: "record_id"}
        )

        frame["dataset_name"] = dataset

        parts.append(frame)

    features = frames["platform_features"]

    parts.append(pd.DataFrame({
        "record_id": (
            features.platform_id
            + "::"
            + features.feature
        ),
        "source_id": features.source_id,
        "dataset_name": "platform_features",
    }))

    records = pd.concat(
        parts,
        ignore_index=True,
    )

    keys = [
        "dataset_name",
        "record_id",
        "source_id",
    ]

    evidence = (
        frames["evidence"][keys]
        .drop_duplicates()
        .assign(has_evidence="Y")
    )

    trace = records.merge(
        evidence,
        on=keys,
        how="left",
        validate="one_to_one",
    )

    trace["source_traceable"] = (
        trace.source_id.isin(
            frames["sources"].source_id
        )
        & trace.has_evidence.eq("Y")
    ).map({True: "Y", False: "N"})

    trace = trace.drop(
        columns="has_evidence"
    )

    trace.to_csv(
        MODEL / "traceability.csv",
        index=False,
        encoding="utf-8",
    )

    # Product hypotheses retain the SQL mapping.

    opportunities = read_csv(
        REPORTS / "sql-analysis"
        / "sql-035_evidence_linked_product_opportunity_hypotheses.csv"
    )

    opportunities = opportunities[[
        "issue_type",
        "proposed_capability",
    ]]

    require(
        opportunities.issue_type.is_unique,
        "Duplicate product opportunity issue type.",
    )

    require(
        set(frames["incidents"].issue_type)
        <= set(opportunities.issue_type),
        "Missing incident-to-opportunity mapping.",
    )

    opportunities.to_csv(
        MODEL / "opportunities.csv",
        index=False,
        encoding="utf-8",
    )

    # Power Query model loader.

    m_code = r'''
let
    Root = "__PROJECT_ROOT__",

    ReadCsv = (RelativePath as text, Types as list) as table =>
        let
            Raw = Csv.Document(
                File.Contents(Root & RelativePath),
                [
                    Delimiter = ",",
                    Encoding = 65001,
                    QuoteStyle = QuoteStyle.Csv
                ]
            ),
            Headers = Table.PromoteHeaders(
                Raw,
                [PromoteAllScalars = true]
            ),
            CleanBlanks = Table.ReplaceValue(
                Headers,
                "",
                null,
                Replacer.ReplaceValue,
                Table.ColumnNames(Headers)
            ),
            Typed = Table.TransformColumnTypes(
                CleanBlanks,
                Types,
                "en-US"
            )
        in
            Typed,

    Sources = ReadCsv(
        "\data\processed\sources.csv",
        {
            {"source_id", type text},
            {"source_url", type text},
            {"published_date", type date},
            {"access_date", type date}
        }
    ),

    AddSource = (Input as table) as table =>
        let
            Joined = Table.NestedJoin(
                Input,
                {"source_id"},
                Sources,
                {"source_id"},
                "Source",
                JoinKind.LeftOuter
            ),
            Expanded = Table.ExpandTableColumn(
                Joined,
                "Source",
                {"source_url"},
                {"source_url"}
            )
        in
            Expanded,

    Platforms = AddSource(
        ReadCsv(
            "\data\processed\platforms.csv",
            {
                {"platform_id", type text},
                {"date_verified", type date}
            }
        )
    ),

    EventsRaw = ReadCsv(
        "\data\processed\events.csv",
        {
            {"event_id", type text},
            {"platform_id", type text},
            {"event_date", type date},
            {"date_collected", type date}
        }
    ),

    EventContext = ReadCsv(
        "\data\processed\event_analysis_context.csv",
        {
            {"event_id", type text}
        }
    ),

    EventJoined = Table.NestedJoin(
        EventsRaw,
        {"event_id"},
        EventContext,
        {"event_id"},
        "Context",
        JoinKind.LeftOuter
    ),

    EventExpanded = Table.ExpandTableColumn(
        EventJoined,
        "Context",
        {
            "date_review_required",
            "venue_review_required",
            "platform_review_required",
            "duplicate_review_required",
            "review_required"
        }
    ),

    Events = AddSource(EventExpanded),

    PricesRaw = ReadCsv(
        "\data\processed\ticket_tiers.csv",
        {
            {"tier_id", type text},
            {"event_id", type text},
            {"price_bdt", Int64.Type},
            {"service_fee_bdt", type number},
            {"group_size", Int64.Type},
            {"date_collected", type date}
        }
    ),

    PriceContext = ReadCsv(
        "\data\processed\ticket_price_analysis_context.csv",
        {
            {"tier_id", type text},
            {"event_id", type text}
        }
    ),

    PriceJoined = Table.NestedJoin(
        PricesRaw,
        {"tier_id", "event_id"},
        PriceContext,
        {"tier_id", "event_id"},
        "Context",
        JoinKind.LeftOuter
    ),

    PriceExpanded = Table.ExpandTableColumn(
        PriceJoined,
        "Context",
        {
            "offering_kind",
            "individual_comparison_candidate",
            "event_status",
            "notes"
        }
    ),

    PriceWithFee = Table.AddColumn(
        PriceExpanded,
        "price_plus_documented_fee_bdt",
        each
            if [service_fee_bdt] = null
                or [price_basis] <> "Base"
            then null
            else [price_bdt] + [service_fee_bdt],
        type nullable number
    ),

    PriceWithPerPerson = Table.AddColumn(
        PriceWithFee,
        "listed_price_per_person_bdt",
        each
            if [group_size] = null
                or [group_size] <= 0
                or not List.Contains(
                    {
                        "Individual Admission",
                        "Group or Promotional Bundle"
                    },
                    [offering_kind]
                )
            then null
            else [price_bdt] / [group_size],
        type nullable number
    ),

    TicketPrices = AddSource(
        Table.AddColumn(
            PriceWithPerPerson,
            "service_fee_pct",
            each
                if [service_fee_bdt] = null
                    or [price_bdt] <= 0
                    or [price_basis] <> "Base"
                then null
                else [service_fee_bdt] / [price_bdt],
            type nullable number
        )
    ),

    IncidentsRaw = ReadCsv(
        "\data\processed\incidents.csv",
        {
            {"incident_id", type text},
            {"incident_date", type date},
            {"reported_on", type date}
        }
    ),

    IncidentContext = ReadCsv(
        "\data\processed\incident_platform_context.csv",
        {
            {"incident_id", type text}
        }
    ),

    IncidentJoined = Table.NestedJoin(
        IncidentsRaw,
        {"incident_id"},
        IncidentContext,
        {"incident_id"},
        "Context",
        JoinKind.LeftOuter
    ),

    IncidentExpanded = Table.ExpandTableColumn(
        IncidentJoined,
        "Context",
        {
            "reported_platform",
            "platform_role"
        }
    ),

    Incidents = AddSource(
        Table.AddColumn(
            IncidentExpanded,
            "reporting_year",
            each
                if [reported_on] = null
                then null
                else Date.Year([reported_on]),
            Int64.Type
        )
    ),

    Features = AddSource(
        ReadCsv(
            "\data\processed\platform_features.csv",
            {
                {"platform_id", type text},
                {"date_checked", type date}
            }
        )
    ),

    Traceability = ReadCsv(
        "\powerbi\model\traceability.csv",
        {
            {"record_id", type text},
            {"source_id", type text},
            {"source_traceable", type text}
        }
    ),

    Opportunities = ReadCsv(
        "\powerbi\model\opportunities.csv",
        {
            {"issue_type", type text},
            {"proposed_capability", type text}
        }
    ),

    FirstDate = Date.StartOfYear(
        List.Min(Events[event_date])
    ),

    LastDate = Date.EndOfYear(
        List.Max(Events[event_date])
    ),

    DateList = List.Dates(
        FirstDate,
        Duration.Days(LastDate - FirstDate) + 1,
        #duration(1, 0, 0, 0)
    ),

    Calendar = Table.FromColumns(
        {DateList},
        {"Date"}
    ),

    DateTyped = Table.TransformColumnTypes(
        Calendar,
        {{"Date", type date}}
    ),

    DateYear = Table.AddColumn(
        DateTyped,
        "Year",
        each Date.Year([Date]),
        Int64.Type
    ),

    DateMonth = Table.AddColumn(
        DateYear,
        "MonthStart",
        each Date.StartOfMonth([Date]),
        type date
    ),

    Dates = Table.AddColumn(
        DateMonth,
        "YearMonth",
        each Date.ToText(
            [Date],
            "yyyy-MM",
            "en-US"
        ),
        type text
    )
in
    [
        Platforms = Platforms,
        Events = Events,
        TicketPrices = TicketPrices,
        Incidents = Incidents,
        Features = Features,
        Sources = Sources,
        Traceability = Traceability,
        Opportunities = Opportunities,
        Dates = Dates
    ]
'''

    m_code = m_code.replace(
        "__PROJECT_ROOT__",
        str(ROOT).replace('"', '""'),
    )

    write_text(
        QUERY / "ModelData.pq",
        m_code,
    )

    for name in [
        "Platforms",
        "Events",
        "TicketPrices",
        "Incidents",
        "Features",
        "Sources",
        "Traceability",
        "Opportunities",
        "Dates",
    ]:
        write_text(
            QUERY / f"{name}.pq",
            f"let\n    Source = ModelData[{name}]\nin\n    Source",
        )

    # DAX measures.

    measures = {
        "Observed Listings":
            "COALESCE(COUNTROWS('Events'), 0)",

        "Observed Platforms":
            "COALESCE(DISTINCTCOUNT('Events'[platform_id]), 0)",

        "Ticket Offerings":
            "COALESCE(COUNTROWS('TicketPrices'), 0)",

        "Priced Events":
            "COALESCE(DISTINCTCOUNT('TicketPrices'[event_id]), 0)",

        "Unpriced Events":
            "[Observed Listings] - [Priced Events]",

        "Pricing Coverage":
            "DIVIDE([Priced Events], [Observed Listings])",

        "Median Listed Price":
            "MEDIAN('TicketPrices'[price_bdt])",

        "Mean Listed Price":
            "AVERAGE('TicketPrices'[price_bdt])",

        "Minimum Listed Price":
            "MIN('TicketPrices'[price_bdt])",

        "Maximum Listed Price":
            "MAX('TicketPrices'[price_bdt])",

        "Price Q1":
            """IF(
                [Ticket Offerings] > 0,
                PERCENTILE.INC('TicketPrices'[price_bdt], 0.25)
            )""",

        "Price Q3":
            """IF(
                [Ticket Offerings] > 0,
                PERCENTILE.INC('TicketPrices'[price_bdt], 0.75)
            )""",

        "Price IQR":
            """IF(
                [Ticket Offerings] > 0,
                [Price Q3] - [Price Q1]
            )""",

        "Individual Candidates":
            """CALCULATE(
                [Ticket Offerings],
                KEEPFILTERS(
                    'TicketPrices'[individual_comparison_candidate] = "Y"
                ),
                KEEPFILTERS('TicketPrices'[price_bdt] > 0),
                KEEPFILTERS('Events'[platform_review_required] = "N")
            )""",

        "Individual Candidate Median":
            """CALCULATE(
                [Median Listed Price],
                KEEPFILTERS(
                    'TicketPrices'[individual_comparison_candidate] = "Y"
                ),
                KEEPFILTERS('TicketPrices'[price_bdt] > 0),
                KEEPFILTERS('Events'[platform_review_required] = "N")
            )""",

        "Documented Fee Records":
            """COALESCE(
                COUNT('TicketPrices'[service_fee_bdt]), 0
            )""",

        "Mean Documented Fee":
            "AVERAGE('TicketPrices'[service_fee_bdt])",

        "Mean Documented Fee Rate":
            "AVERAGE('TicketPrices'[service_fee_pct])",

        "Free Offerings":
            """CALCULATE(
                [Ticket Offerings],
                KEEPFILTERS('TicketPrices'[price_bdt] = 0)
            )""",

        "Reported Incidents":
            "COALESCE(COUNTROWS('Incidents'), 0)",

        "High or Critical Incidents":
            """CALCULATE(
                [Reported Incidents],
                KEEPFILTERS(
                    'Incidents'[severity] IN {"High", "Critical"}
                )
            )""",

        "Unmapped Incident Records":
            """CALCULATE(
                [Reported Incidents],
                KEEPFILTERS(ISBLANK('Incidents'[platform_id]))
            )""",

        "Known Incident Dates":
            "COALESCE(COUNT('Incidents'[incident_date]), 0)",

        "Incident Date Completeness":
            "DIVIDE([Known Incident Dates], [Reported Incidents])",

        "Feature Assessments":
            "COALESCE(COUNTROWS('Features'), 0)",

        "Documented Features":
            """CALCULATE(
                [Feature Assessments],
                KEEPFILTERS('Features'[available] = "Y")
            )""",

        "Unavailable Features":
            """CALCULATE(
                [Feature Assessments],
                KEEPFILTERS('Features'[available] = "N")
            )""",

        "Unknown Features":
            """CALCULATE(
                [Feature Assessments],
                KEEPFILTERS('Features'[available] = "Unknown")
            )""",

        "Documented Feature Coverage":
            "DIVIDE([Documented Features], [Feature Assessments])",

        "Feature Evidence Completeness":
            """DIVIDE(
                [Documented Features] + [Unavailable Features],
                [Feature Assessments]
            )""",

        "Source Count":
            "COALESCE(COUNTROWS('Sources'), 0)",

        "Traceable Records":
            """COALESCE(
                CALCULATE(
                    COUNTROWS('Traceability'),
                    KEEPFILTERS(
                        'Traceability'[source_traceable] = "Y"
                    )
                ),
                0
            )""",

        "Source Traceability Rate":
            """DIVIDE(
                [Traceable Records],
                COUNTROWS('Traceability')
            )""",

        "Event Review Flags":
            """CALCULATE(
                [Observed Listings],
                KEEPFILTERS('Events'[review_required] = "Y")
            )""",

        "Unflagged Attribution Listings":
            """CALCULATE(
                [Observed Listings],
                KEEPFILTERS(
                    'Events'[platform_review_required] = "N"
                )
            )""",

        "Time Analysis Listings":
            """CALCULATE(
                [Observed Listings],
                KEEPFILTERS(
                    'Events'[date_review_required] = "N"
                )
            )""",

        "Average Review Rating": "BLANK()",
        "Low Rating Share": "BLANK()",
        "Complaint Theme Frequency": "BLANK()",

        "Review Data Status":
            '"N/A - No eligible reviews collected"',
    }

    # Validate against the actual SQL scorecard.

    kpis = read_csv(
        REPORTS / "sql-analysis" / "kpi_scorecard.csv"
    )

    kpi_mapping = {
        "KPI-001": "[Observed Listings]",
        "KPI-002": "[Observed Platforms]",
        "KPI-003": "[Ticket Offerings]",
        "KPI-004": "[Median Listed Price]",
        "KPI-005": "[Mean Listed Price]",
        "KPI-006": "100 * [Pricing Coverage]",
        "KPI-007": "[Price IQR]",
        "KPI-008": "[Reported Incidents]",
        "KPI-009": "100 * [Documented Feature Coverage]",
        "KPI-010": "100 * [Feature Evidence Completeness]",
        "KPI-011": "[Average Review Rating]",
        "KPI-012": "[Low Rating Share]",
        "KPI-013": "[Complaint Theme Frequency]",
        "KPI-014": "100 * [Source Traceability Rate]",
    }

    require(
        len(kpis) == 14
        and set(kpis.kpi_id) == set(kpi_mapping),
        "SQL KPI definitions differ.",
    )

    validation_rows = []

    for row in kpis.itertuples(index=False):
        expression = kpi_mapping[row.kpi_id]

        if row.status == "N/A":
            expected = "BLANK()"

            condition = (
                f"ISBLANK({expression})"
            )
        else:
            expected = str(
                float(row.metric_value)
            )

            condition = (
                f"NOT ISBLANK({expression})"
                f" && ABS(({expression}) - {expected})"
                f" <= 0.005001"
            )

        validation_rows.append(
            "    ROW("
            f'"KPI ID", "{row.kpi_id}", '
            f'"SQL Value", {expected}, '
            f'"DAX Value", {expression}, '
            f'"Status", IF({condition}, "PASS", "FAIL")'
            ")"
        )

    validation_query = (
        "EVALUATE\nUNION(\n"
        + ",\n".join(validation_rows)
        + "\n)\nORDER BY [KPI ID]"
    )

    definitions = [
        f"    MEASURE 'Platforms'[{name}] = {expression}"
        for name, expression in measures.items()
    ]

    write_text(
        DAX / "01_create_measures.dax",
        "DEFINE\n"
        + "\n\n".join(definitions)
        + "\n\n"
        + validation_query,
    )

    write_text(
        DAX / "02_validate_kpis.dax",
        validation_query,
    )

    write_text(
        DAX / "03_validate_platform_filters.dax",
        '''
EVALUATE
SUMMARIZECOLUMNS(
    'Platforms'[platform_name],
    "Listings", [Observed Listings],
    "Priced Events", [Priced Events],
    "Offerings", [Ticket Offerings],
    "Features", [Feature Assessments],
    "Documented", [Documented Features],
    "Unknown", [Unknown Features],
    "Incidents", [Reported Incidents]
)
ORDER BY 'Platforms'[platform_name]
''',
    )

    # Theme.

    theme = {
        "name": "Bangladesh Event Ticketing Intelligence",
        "dataColors": [
            "#2563EB",
            "#0D9488",
            "#7C3AED",
            "#F59E0B",
            "#64748B",
            "#DC2626",
            "#0891B2",
        ],
        "background": "#F8FAFC",
        "foreground": "#14283F",
        "tableAccent": "#0F766E",
    }

    write_text(
        OUTPUT / "Event-Ticketing-Theme.json",
        json.dumps(theme, indent=2),
    )

    # Relationship reference.

    relationships = [
        ("Platforms", "platform_id", "Events", "platform_id"),
        ("Platforms", "platform_id", "Incidents", "platform_id"),
        ("Platforms", "platform_id", "Features", "platform_id"),
        ("Events", "event_id", "TicketPrices", "event_id"),
        ("Dates", "Date", "Events", "event_date"),
        ("Opportunities", "issue_type", "Incidents", "issue_type"),
    ]

    pd.DataFrame(
        [
            {
                "one_table": one,
                "one_column": one_col,
                "many_table": many,
                "many_column": many_col,
                "cardinality": "One to many",
                "cross_filter": "Single",
                "active": "Yes",
            }
            for one, one_col, many, many_col
            in relationships
        ]
    ).to_csv(
        MODEL / "relationships.csv",
        index=False,
        encoding="utf-8",
    )

    report = {
        "preparation_status": "PASS",
        "previous_phases_validated": True,
        "power_query_model_tables": 9,
        "planned_relationships": len(relationships),
        "dax_measures_prepared": len(measures),
        "kpi_validation_queries_prepared": True,
        "traceability_records": len(trace),
        "report_pages_planned": 5,
        "power_bi_model_loaded": False,
        "dax_execution_verified": False,
        "pbix_created": False,
    }

    write_text(
        OUTPUT / "power_bi_preparation_report.json",
        json.dumps(report, indent=2),
    )

    print("Previous phases: PASSED")
    print("Power Query tables:", 9)
    print("Planned relationships:", len(relationships))
    print("DAX measures prepared:", len(measures))
    print("Traceability records:", len(trace))
    print("Power BI preparation: PASSED")


if __name__ == "__main__":
    main()
