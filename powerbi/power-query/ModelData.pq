let
    Root = "D:\Shaddy Projects\bangladesh-event-ticketing-analytics",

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
