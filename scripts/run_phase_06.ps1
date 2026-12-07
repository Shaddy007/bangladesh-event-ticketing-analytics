$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Data = Join-Path $Root "data\processed"
$Reports = Join-Path $Root "reports"
$Sql = Join-Path $Reports "sql-analysis"
$Python = Join-Path $Reports "python-analysis"
$Output = Join-Path $Root "excel"

New-Item -ItemType Directory -Path $Output -Force | Out-Null

$WorkbookPath = Join-Path $Output "Bangladesh-Event-Ticketing-Analysis.xlsx"
$TempPath = Join-Path $Output ("build-" + [guid]::NewGuid() + ".xlsx")

$Culture = [System.Globalization.CultureInfo]::InvariantCulture

function Require($Condition, $Message) {
    if (-not $Condition) {
        throw $Message
    }
}

function Read-CsvFile($Path) {
    Import-Csv -LiteralPath $Path -Encoding UTF8
}

function Read-JsonFile($Path) {
    Get-Content -LiteralPath $Path -Raw -Encoding UTF8 |
        ConvertFrom-Json
}

function Color($Hex) {
    $Hex = $Hex.TrimStart("#")
    $R = [Convert]::ToInt32($Hex.Substring(0, 2), 16)
    $G = [Convert]::ToInt32($Hex.Substring(2, 2), 16)
    $B = [Convert]::ToInt32($Hex.Substring(4, 2), 16)

    return ($R + 256 * $G + 65536 * $B)
}

function Assert-Close($Actual, $Expected, $Label) {
    Require (
        [Math]::Abs(
            [double]$Actual - [double]$Expected
        ) -le 0.005001
    ) "Reconciliation failed: $Label"
}

# ======================================================
# 1. VERIFY PREVIOUS PHASES
# ======================================================

$Phase03 = Read-JsonFile (
    Join-Path $Reports "phase_03_etl_report.json"
)

$Phase04 = Read-JsonFile (
    Join-Path $Sql "phase_04_sql_report.json"
)

$Phase05 = Read-JsonFile (
    Join-Path $Python "phase_05_python_report.json"
)

Require (
    $Phase03.database_reconciled -eq $true
) "Phase 03 database reconciliation is incomplete."

Require (
    $Phase04.status -eq "PASS" -and
    $Phase04.queries_passed -eq 40
) "Phase 04 SQL analysis is incomplete."

Require (
    $Phase05.status -eq "PASS" -and
    $Phase05.kpis_reconciled -eq 14
) "Phase 05 Python analysis is incomplete."

$PythonKpis = @(
    Read-CsvFile (
        Join-Path $Python "tables\python_sql_kpi_reconciliation.csv"
    )
)

Require (
    $PythonKpis.Count -eq 14 -and
    @(
        $PythonKpis |
        Where-Object {
            $_.reconciliation_status -ne "PASS"
        }
    ).Count -eq 0
) "Python KPI reconciliation failed."

$Frames = @{}

foreach ($Name in @(
    "sources",
    "platforms",
    "events",
    "ticket_tiers",
    "incidents",
    "platform_features",
    "reviews",
    "themes",
    "review_themes",
    "evidence"
)) {
    $Frames[$Name] = @(
        Read-CsvFile (Join-Path $Data "$Name.csv")
    )

    Require (
        $Frames[$Name].Count -eq
        [int]$Phase04.database_table_counts.$Name
    ) "Dataset count mismatch: $Name"
}

Require (
    $Frames["reviews"].Count -eq 0
) "New reviews require separate validation."

$PlatformMap = @{}
$SourceMap = @{}
$EventMap = @{}
$PriceEventIds = @{}
$EventContext = @{}
$PriceContext = @{}
$IncidentContext = @{}

foreach ($Row in $Frames["platforms"]) {
    Require (
        -not $PlatformMap.ContainsKey($Row.platform_id)
    ) "Duplicate platform ID."

    $PlatformMap[$Row.platform_id] = $Row.platform_name
}

foreach ($Row in $Frames["sources"]) {
    Require (
        -not $SourceMap.ContainsKey($Row.source_id)
    ) "Duplicate source ID."

    $SourceMap[$Row.source_id] = $Row.source_url
}

foreach ($Row in @(
    Read-CsvFile (
        Join-Path $Data "event_analysis_context.csv"
    )
)) {
    Require (
        -not $EventContext.ContainsKey($Row.event_id)
    ) "Duplicate event context ID."

    $EventContext[$Row.event_id] = $Row
}

foreach ($Row in @(
    Read-CsvFile (
        Join-Path $Data "ticket_price_analysis_context.csv"
    )
)) {
    Require (
        -not $PriceContext.ContainsKey($Row.tier_id)
    ) "Duplicate price context ID."

    $PriceContext[$Row.tier_id] = $Row
}

foreach ($Row in @(
    Read-CsvFile (
        Join-Path $Data "incident_platform_context.csv"
    )
)) {
    Require (
        -not $IncidentContext.ContainsKey($Row.incident_id)
    ) "Duplicate incident context ID."

    $IncidentContext[$Row.incident_id] = $Row
}

foreach ($Row in $Frames["ticket_tiers"]) {
    $PriceEventIds[$Row.event_id] = $true
}

Write-Output "Previous phase validation: PASSED"

# ======================================================
# 2. PREPARE EXCEL ANALYTICAL DATASETS
# ======================================================

$Events = @(
    foreach ($Row in $Frames["events"]) {
        Require (
            $PlatformMap.ContainsKey($Row.platform_id)
        ) "Orphan event platform."

        Require (
            $EventContext.ContainsKey($Row.event_id)
        ) "Missing event context."

        Require (
            -not $EventMap.ContainsKey($Row.event_id)
        ) "Duplicate event ID."

        $Context = $EventContext[$Row.event_id]

        $Item = [pscustomobject][ordered]@{
            event_id = $Row.event_id
            platform_id = $Row.platform_id
            platform_name = $PlatformMap[$Row.platform_id]
            event_name = $Row.event_name
            category = $Row.category
            city = $Row.city
            venue = $Row.venue
            event_date = $Row.event_date
            event_year = $Row.event_date.Substring(0, 4)
            event_month = $Row.event_date.Substring(0, 7)
            event_status = $Row.event_status
            has_price = [int]$PriceEventIds.ContainsKey(
                $Row.event_id
            )
            date_review_required = $Context.date_review_required
            venue_review_required = $Context.venue_review_required
            platform_review_required = $Context.platform_review_required
            duplicate_review_required = $Context.duplicate_review_required
            review_required = $Context.review_required
            source_id = $Row.source_id
            source_url = $SourceMap[$Row.source_id]
            date_collected = $Row.date_collected
        }

        $EventMap[$Row.event_id] = $Item

        $Item
    }
)

$Prices = @(
    foreach ($Row in $Frames["ticket_tiers"]) {
        Require (
            $EventMap.ContainsKey($Row.event_id)
        ) "Orphan ticket tier."

        Require (
            $PriceContext.ContainsKey($Row.tier_id)
        ) "Missing pricing context."

        $Event = $EventMap[$Row.event_id]
        $Context = $PriceContext[$Row.tier_id]

        Require (
            $Context.event_id -eq $Row.event_id
        ) "Price context event mismatch."

        Assert-Close `
            $Row.price_bdt `
            $Context.listed_price_bdt `
            $Row.tier_id

        [pscustomobject][ordered]@{
            tier_id = $Row.tier_id
            event_id = $Row.event_id
            event_name = $Event.event_name
            platform_name = $Event.platform_name
            category = $Event.category
            city = $Event.city
            tier_name = $Row.tier_name
            tier_type = $Row.tier_type
            offering_kind = $Context.offering_kind
            comparison_candidate = $Context.individual_comparison_candidate
            price_bdt = $Row.price_bdt
            price_basis = $Row.price_basis
            service_fee_bdt = $Row.service_fee_bdt
            price_plus_documented_fee_bdt = $Context.listed_price_plus_documented_fee_bdt
            group_size = $Row.group_size
            listed_price_per_person_bdt = $Context.listed_price_per_person_bdt
            service_fee_pct = $Context.service_fee_pct
            sold_out = $Row.sold_out
            event_status = $Event.event_status
            platform_review_required = $Event.platform_review_required
            source_id = $Row.source_id
            source_url = $SourceMap[$Row.source_id]
            notes = $Context.notes
        }
    }
)

$Incidents = @(
    foreach ($Row in $Frames["incidents"]) {
        Require (
            $IncidentContext.ContainsKey($Row.incident_id)
        ) "Missing incident context."

        $Context = $IncidentContext[$Row.incident_id]

        Require (
            $Context.registered_platform_id -eq $Row.platform_id
        ) "Incident platform mapping mismatch."

        $Registered = ""

        if ($Row.platform_id) {
            Require (
                $PlatformMap.ContainsKey($Row.platform_id)
            ) "Invalid registered incident platform."

            $Registered = $PlatformMap[$Row.platform_id]
        }

        [pscustomobject][ordered]@{
            incident_id = $Row.incident_id
            incident_date = $Row.incident_date
            reported_on = $Row.reported_on
            registered_platform = $Registered
            reported_platform = $Context.reported_platform
            platform_role = $Context.platform_role
            event_name = $Row.event_name
            issue_type = $Row.issue_type
            description = $Row.description
            severity = $Row.severity
            verification_status = $Row.verification_status
            source_id = $Row.source_id
            source_url = $SourceMap[$Row.source_id]
        }
    }
)

$Features = @(
    foreach ($Row in $Frames["platform_features"]) {
        Require (
            $PlatformMap.ContainsKey($Row.platform_id)
        ) "Invalid feature platform."

        [pscustomobject][ordered]@{
            platform_id = $Row.platform_id
            platform_name = $PlatformMap[$Row.platform_id]
            feature = $Row.feature
            available = $Row.available
            applicability = $Row.applicability
            date_checked = $Row.date_checked
            source_id = $Row.source_id
            source_url = $SourceMap[$Row.source_id]
            notes = $Row.notes
        }
    }
)

$Traceability = @(
    Read-CsvFile (
        Join-Path $Python "tables\source_traceability_summary.csv"
    )
)

$SqlKpis = @(
    Read-CsvFile (Join-Path $Sql "kpi_scorecard.csv")
)

Require (
    $SqlKpis.Count -eq 14
) "Incorrect SQL KPI inventory."

$PlatformNames = @(
    $Frames["platforms"].platform_name |
    Sort-Object -Unique
)

$Categories = @(
    $Events.category |
    Sort-Object -Unique
)

$WorkbookSheets = @()
$Excel = $null
$Book = $null

$Navy = Color "14283F"
$Blue = Color "2563EB"
$Teal = Color "0F766E"
$LightBlue = Color "EFF6FF"
$LightGray = Color "F3F4F6"
$White = Color "FFFFFF"
$Dark = Color "1F2937"
$Muted = Color "64748B"
$Green = Color "DCFCE7"
$Red = Color "FEE2E2"
$Amber = Color "FEF3C7"

function New-Sheet($Name) {
    $Last = $Book.Worksheets.Item(
        $Book.Worksheets.Count
    )

    $Sheet = $Book.Worksheets.Add(
        [Type]::Missing,
        $Last
    )

    $Sheet.Name = $Name

    return $Sheet
}

function Add-Title($Sheet, $Address, $Title) {
    $Range = $Sheet.Range($Address)

    $Range.Merge()
    $Range.Cells.Item(1, 1).Value2 = $Title
    $Range.Interior.Color = $Navy
    $Range.Font.Color = $White
    $Range.Font.Bold = $true
    $Range.Font.Size = 17
    $Range.RowHeight = 28
    $Range.VerticalAlignment = -4108
}

function Add-Section($Range, $Text) {
    $Range.Merge()
    $Range.Cells.Item(1, 1).Value2 = $Text
    $Range.Interior.Color = $Teal
    $Range.Font.Color = $White
    $Range.Font.Bold = $true
    $Range.RowHeight = 23
}

function New-DataSheet(
    $Name,
    $TableName,
    [object[]]$Rows,
    [string[]]$NumericColumns = @()
) {
    Require (
        $Rows.Count -gt 0
    ) "Cannot create an empty table: $Name"

    $Sheet = New-Sheet $Name

    $Columns = @(
        $Rows[0].PSObject.Properties.Name
    )

    $RowCount = $Rows.Count + 1
    $ColCount = $Columns.Count

    $Matrix = [object[,]]::new(
        $RowCount,
        $ColCount
    )

    for ($C = 0; $C -lt $ColCount; $C++) {
        $Matrix[0, $C] = $Columns[$C]

        $ColumnRange = $Sheet.Range(
            $Sheet.Cells.Item(2, $C + 1),
            $Sheet.Cells.Item($RowCount, $C + 1)
        )

        if ($NumericColumns -contains $Columns[$C]) {
            $ColumnRange.NumberFormat = "#,##0.##"
        }
        else {
            $ColumnRange.NumberFormat = "@"
        }
    }

    for ($R = 0; $R -lt $Rows.Count; $R++) {
        for ($C = 0; $C -lt $ColCount; $C++) {
            $Column = $Columns[$C]
            $Value = $Rows[$R].$Column

            if (
                $null -eq $Value -or
                [string]$Value -eq ""
            ) {
                $Matrix[($R + 1), $C] = $null
            }
            elseif ($NumericColumns -contains $Column) {
                $Matrix[($R + 1), $C] = [double]::Parse(
                    [string]$Value,
                    $Culture
                )
            }
            else {
                $Text = [string]$Value

                if ($Text -match "^[=+\-@]") {
                    $Text = "'" + $Text
                }

                $Matrix[($R + 1), $C] = $Text
            }
        }
    }

    $Range = $Sheet.Range(
        $Sheet.Cells.Item(1, 1),
        $Sheet.Cells.Item($RowCount, $ColCount)
    )

    $Range.Value2 = $Matrix
    $Range.Font.Name = "Calibri"
    $Range.Font.Size = 11
    $Range.VerticalAlignment = -4160

    $Table = $Sheet.ListObjects.Add(
        1,
        $Range,
        [Type]::Missing,
        1
    )

    $Table.Name = $TableName
    $Table.TableStyle = "TableStyleMedium2"

    $Range.Columns.AutoFit() | Out-Null

    for ($C = 1; $C -le $ColCount; $C++) {
        $Col = $Sheet.Columns.Item($C)

        $Col.ColumnWidth = [Math]::Max(
            12,
            [Math]::Min(
                38,
                [double]$Col.ColumnWidth
            )
        )
    }

    $Header = $Sheet.Range(
        $Sheet.Cells.Item(1, 1),
        $Sheet.Cells.Item(1, $ColCount)
    )

    $Header.WrapText = $true
    $Header.RowHeight = 32

    $Table.DataBodyRange.WrapText = $true
    $Table.DataBodyRange.Rows.AutoFit() | Out-Null

    foreach ($Column in $Table.ListColumns) {
        if (
            $Column.Name -match "price|fee" -and
            $NumericColumns -contains $Column.Name
        ) {
            $Column.DataBodyRange.NumberFormat = "#,##0.00"
        }
    }

    $Sheet.Activate()
    $Excel.ActiveWindow.DisplayGridlines = $false
    $Excel.ActiveWindow.SplitRow = 1
    $Excel.ActiveWindow.FreezePanes = $true

    Write-Output "$Name : $($Rows.Count) records"
}

function Add-StatusFormatting($Range) {
    foreach ($Status in @("Y", "N", "Unknown")) {
        $Formula = '="' + $Status + '"'

        $Condition = $Range.FormatConditions.Add(
            1,
            3,
            $Formula
        )

        if ($Status -eq "Y") {
            $Condition.Interior.Color = $Green
        }
        elseif ($Status -eq "N") {
            $Condition.Interior.Color = $Red
        }
        else {
            $Condition.Interior.Color = $LightGray
        }
    }
}

function Add-Chart(
    $Sheet,
    $Source,
    $Anchor,
    $Title,
    $ChartType
) {
    $Cell = $Sheet.Range($Anchor)

    $Object = $Sheet.ChartObjects().Add(
        $Cell.Left,
        $Cell.Top,
        500,
        245
    )

    $Chart = $Object.Chart
    $Chart.ChartType = $ChartType
    $Chart.SetSourceData($Sheet.Range($Source), 2)
    $Chart.HasTitle = $true
    $Chart.ChartTitle.Text = $Title
    $Chart.HasLegend = $false

    $Series = $Chart.SeriesCollection(1)
    $Series.Format.Fill.ForeColor.RGB = $Blue
}

function New-Pivot(
    $Sheet,
    $SourceTable,
    $Destination,
    $PivotName,
    $RowField,
    $ColumnField,
    $CountField
) {
    $Cache = $Book.PivotCaches().Create(
        1,
        $SourceTable
    )

    $Pivot = $Cache.CreatePivotTable(
        $Sheet.Range($Destination),
        $PivotName
    )

    $Row = $Pivot.PivotFields($RowField)
    $Row.Orientation = 1
    $Row.Position = 1

    if ($ColumnField) {
        $Column = $Pivot.PivotFields($ColumnField)
        $Column.Orientation = 2
        $Column.Position = 1
    }

    $null = $Pivot.AddDataField(
        $Pivot.PivotFields($CountField),
        "Record Count",
        -4112
    )

    $Pivot.TableStyle2 = "PivotStyleMedium9"
    $null = $Pivot.RefreshTable()

    return $Pivot
}

# ======================================================
# 3. CREATE NATIVE EXCEL WORKBOOK
# ======================================================

try {
    $Excel = New-Object -ComObject Excel.Application

    $Excel.Visible = $false
    $Excel.DisplayAlerts = $false
    $Excel.ScreenUpdating = $false

    $Book = $Excel.Workbooks.Add(-4167)

    $Dashboard = $Book.Worksheets.Item(1)
    $Dashboard.Name = "Dashboard"

    $KpiSheet = New-Sheet "KPI Scorecard"
    $PivotSheet = New-Sheet "Pivot Analysis"

    New-DataSheet "Events" "tblEvents" $Events @(
        "event_year",
        "has_price"
    )

    New-DataSheet "Ticket Prices" "tblPrices" $Prices @(
        "price_bdt",
        "service_fee_bdt",
        "price_plus_documented_fee_bdt",
        "group_size",
        "listed_price_per_person_bdt",
        "service_fee_pct"
    )

    New-DataSheet "Incidents" "tblIncidents" $Incidents

    New-DataSheet "Competitor Features" "tblFeatures" $Features

    New-DataSheet "Platforms" "tblPlatforms" $Frames["platforms"]

    New-DataSheet "Sources" "tblSources" $Frames["sources"]

    New-DataSheet "Traceability" "tblTraceability" $Traceability @(
        "total_records",
        "traceable_records",
        "source_traceability_pct"
    )

    $FeatureSheet = $Book.Worksheets.Item(
        "Competitor Features"
    )

    Add-StatusFormatting (
        $FeatureSheet.ListObjects.Item(
            "tblFeatures"
        ).ListColumns.Item(
            "available"
        ).DataBodyRange
    )

    # ==================================================
    # 4. INTERACTIVE DASHBOARD
    # ==================================================

    $Dashboard.Range("A1:L35").Font.Name = "Calibri"
    $Dashboard.Range("A1:L35").Font.Color = $Dark
    $Dashboard.Range("A1:L35").Interior.Color = $White

    $Dashboard.Range("A:A").ColumnWidth = 32
    $Dashboard.Range("B:B").ColumnWidth = 17
    $Dashboard.Range("C:C").ColumnWidth = 3
    $Dashboard.Range("D:D").ColumnWidth = 27
    $Dashboard.Range("E:E").ColumnWidth = 17
    $Dashboard.Range("F:L").ColumnWidth = 13
    $Dashboard.Range("A4:L34").RowHeight = 24

    Add-Title `
        $Dashboard `
        "A1:L2" `
        "Bangladesh Event Ticketing | Market Intelligence"

    $Dashboard.Range("A3").Value2 = "Select platform"

    $Dashboard.Range("B3").Value2 = "All"
    $Dashboard.Range("B3").Interior.Color = $LightBlue
    $Dashboard.Range("B3").Font.Bold = $true

    $FilterList = (
        @("All") + $PlatformNames
    ) -join ","

    Require (
        $FilterList.Length -le 255
    ) "Platform validation list exceeds Excel limit."

    $Dashboard.Range("B3").Validation.Delete()

    $Dashboard.Range("B3").Validation.Add(
        3,
        1,
        1,
        $FilterList
    )

    $Dashboard.Range("B3").Validation.InCellDropdown = $true
    $Dashboard.Range("B3").Validation.ShowError = $true

    Add-Section (
        $Dashboard.Range("A5:B5")
    ) "Market and pricing"

    Add-Section (
        $Dashboard.Range("D5:E5")
    ) "Trust and feature evidence"

    $Dashboard.Range("A6").Value2 = "Observed event listings"
    $Dashboard.Range("A7").Value2 = "Listings with prices"
    $Dashboard.Range("A8").Value2 = "Pricing evidence coverage"
    $Dashboard.Range("A9").Value2 = "Listed offerings"
    $Dashboard.Range("A10").Value2 = "Mean listed price (BDT)"
    $Dashboard.Range("A11").Value2 = "Documented fee records"

    $Dashboard.Range("B6").Formula = '=IF($B$3="All",COUNTA(tblEvents[event_id]),COUNTIF(tblEvents[platform_name],$B$3))'

    $Dashboard.Range("B7").Formula = '=IF($B$3="All",SUM(tblEvents[has_price]),SUMIF(tblEvents[platform_name],$B$3,tblEvents[has_price]))'

    $Dashboard.Range("B8").Formula = '=IF(B6=0,"N/A",B7/B6)'

    $Dashboard.Range("B9").Formula = '=IF($B$3="All",COUNTA(tblPrices[tier_id]),COUNTIF(tblPrices[platform_name],$B$3))'

    $Dashboard.Range("B10").Formula = '=IFERROR(IF($B$3="All",AVERAGE(tblPrices[price_bdt]),AVERAGEIF(tblPrices[platform_name],$B$3,tblPrices[price_bdt])),"N/A")'

    $Dashboard.Range("B11").Formula = '=IF($B$3="All",COUNT(tblPrices[service_fee_bdt]),COUNTIFS(tblPrices[platform_name],$B$3,tblPrices[service_fee_bdt],"<>"))'

    $Dashboard.Range("D6").Value2 = "Associated incident records"
    $Dashboard.Range("D7").Value2 = "Feature assessments"
    $Dashboard.Range("D8").Value2 = "Documented features"
    $Dashboard.Range("D9").Value2 = "Unknown features"
    $Dashboard.Range("D10").Value2 = "Feature evidence completeness"
    $Dashboard.Range("D11").Value2 = "Eligible app reviews"

    $Dashboard.Range("E6").Formula = '=IF($B$3="All",COUNTA(tblIncidents[incident_id]),COUNTIF(tblIncidents[registered_platform],$B$3))'

    $Dashboard.Range("E7").Formula = '=IF($B$3="All",COUNTA(tblFeatures[feature]),COUNTIF(tblFeatures[platform_name],$B$3))'

    $Dashboard.Range("E8").Formula = '=IF($B$3="All",COUNTIF(tblFeatures[available],"Y"),COUNTIFS(tblFeatures[platform_name],$B$3,tblFeatures[available],"Y"))'

    $Dashboard.Range("E9").Formula = '=IF($B$3="All",COUNTIF(tblFeatures[available],"Unknown"),COUNTIFS(tblFeatures[platform_name],$B$3,tblFeatures[available],"Unknown"))'

    $Dashboard.Range("E10").Formula = '=IF(E7=0,"N/A",(E7-E9)/E7)'

    $Dashboard.Range("E11").Value2 = "N/A"

    $Dashboard.Range("B6:B11").Interior.Color = $LightBlue
    $Dashboard.Range("E6:E11").Interior.Color = $LightBlue
    $Dashboard.Range("B6:B11").Font.Bold = $true
    $Dashboard.Range("E6:E11").Font.Bold = $true
    $Dashboard.Range("B6:B11").Font.Size = 15
    $Dashboard.Range("E6:E11").Font.Size = 15
    $Dashboard.Range("B6:B11").NumberFormat = "#,##0"
    $Dashboard.Range("E6:E11").NumberFormat = "#,##0"
    $Dashboard.Range("B8").NumberFormat = "0.00%"
    $Dashboard.Range("E10").NumberFormat = "0.00%"
    $Dashboard.Range("B10").NumberFormat = "#,##0.00"

    $Dashboard.Range("A13:E14").Merge()
    $Dashboard.Range("A13").Value2 = "Collected listings, not market share. Listed prices have mixed offering and fee bases. Incident association does not establish liability."
    $Dashboard.Range("A13:E14").WrapText = $true
    $Dashboard.Range("A13:E14").Font.Color = $Muted
    $Dashboard.Range("A13:E14").Font.Italic = $true

    $Dashboard.Range("A16").Value2 = "Event category"
    $Dashboard.Range("B16").Value2 = "Listings"

    $RowNumber = 17

    foreach ($Category in $Categories) {
        $Dashboard.Cells.Item(
            $RowNumber,
            1
        ).Value2 = $Category

        $Formula = '=IF($B$3="All",COUNTIF(tblEvents[category],A{0}),COUNTIFS(tblEvents[category],A{0},tblEvents[platform_name],$B$3))' -f $RowNumber

        $Dashboard.Cells.Item(
            $RowNumber,
            2
        ).Formula = $Formula

        $RowNumber++
    }

    $CategoryEnd = $RowNumber - 1

    $Dashboard.Range("D16").Value2 = "Feature evidence"
    $Dashboard.Range("E16").Value2 = "Assessments"

    $RowNumber = 17

    foreach ($Status in @("Y", "N", "Unknown")) {
        $Dashboard.Cells.Item(
            $RowNumber,
            4
        ).Value2 = $Status

        $Formula = '=IF($B$3="All",COUNTIF(tblFeatures[available],D{0}),COUNTIFS(tblFeatures[available],D{0},tblFeatures[platform_name],$B$3))' -f $RowNumber

        $Dashboard.Cells.Item(
            $RowNumber,
            5
        ).Formula = $Formula

        $RowNumber++
    }

    foreach ($Address in @("A16:B16", "D16:E16")) {
        $Dashboard.Range($Address).Interior.Color = $Navy
        $Dashboard.Range($Address).Font.Color = $White
        $Dashboard.Range($Address).Font.Bold = $true
    }

    $null = $Dashboard.Range(
        "B17:B$CategoryEnd"
    ).FormatConditions.AddDatabar()

    Add-Chart `
        $Dashboard `
        "A16:B$CategoryEnd" `
        "F5" `
        "Collected Listings by Category" `
        57

    Add-Chart `
        $Dashboard `
        "D16:E19" `
        "F19" `
        "Feature Evidence Status" `
        51

    $Dashboard.Range("A28:E29").Merge()
    $Dashboard.Range("A28").Value2 = "Unknown feature status means insufficient documentation, not confirmed absence."
    $Dashboard.Range("A28:E29").WrapText = $true
    $Dashboard.Range("A28:E29").Interior.Color = $Amber

    $Dashboard.Range("A31:E32").Merge()
    $Dashboard.Range("A31").Value2 = "Review-based sentiment and rating metrics are unavailable because no eligible event-related customer reviews were collected."
    $Dashboard.Range("A31:E32").WrapText = $true

    # ==================================================
    # 5. KPI SCORECARD
    # ==================================================

    Add-Title `
        $KpiSheet `
        "A1:G2" `
        "KPI Scorecard | Excel vs SQL"

    $Headers = @(
        "KPI ID",
        "Metric",
        "SQL Result",
        "Excel Result",
        "Reconciliation",
        "Unit",
        "Interpretation"
    )

    for ($C = 0; $C -lt $Headers.Count; $C++) {
        $KpiSheet.Cells.Item(
            4,
            $C + 1
        ).Value2 = $Headers[$C]
    }

    $KpiSheet.Range("A4:G4").Interior.Color = $Navy
    $KpiSheet.Range("A4:G4").Font.Color = $White
    $KpiSheet.Range("A4:G4").Font.Bold = $true

    $Formulas = @{
        "KPI-001" = '=COUNTA(tblEvents[event_id])'
        "KPI-002" = '=SUMPRODUCT(1/COUNTIF(tblEvents[platform_id],tblEvents[platform_id]))'
        "KPI-003" = '=COUNTA(tblPrices[tier_id])'
        "KPI-004" = '=MEDIAN(tblPrices[price_bdt])'
        "KPI-005" = '=AVERAGE(tblPrices[price_bdt])'
        "KPI-006" = '=100*SUM(tblEvents[has_price])/COUNTA(tblEvents[event_id])'
        "KPI-007" = '=QUARTILE(tblPrices[price_bdt],3)-QUARTILE(tblPrices[price_bdt],1)'
        "KPI-008" = '=COUNTA(tblIncidents[incident_id])'
        "KPI-009" = '=100*COUNTIF(tblFeatures[available],"Y")/COUNTA(tblFeatures[feature])'
        "KPI-010" = '=100*(COUNTIF(tblFeatures[available],"Y")+COUNTIF(tblFeatures[available],"N"))/COUNTA(tblFeatures[feature])'
        "KPI-014" = '=100*SUM(tblTraceability[traceable_records])/SUM(tblTraceability[total_records])'
    }

    $KpiSheet.Range("C5:D18").NumberFormat = "#,##0.00"

    $R = 5

    foreach ($Row in $SqlKpis) {
        $KpiSheet.Cells.Item($R, 1).Value2 = $Row.kpi_id
        $KpiSheet.Cells.Item($R, 2).Value2 = $Row.kpi_name

        if ($Row.status -eq "N/A") {
            $KpiSheet.Cells.Item($R, 3).Value2 = "N/A"
        }
        else {
            $KpiSheet.Cells.Item($R, 3).Value2 = [double]::Parse(
                $Row.metric_value,
                $Culture
            )
        }

        if ($Formulas.ContainsKey($Row.kpi_id)) {
            $KpiSheet.Cells.Item(
                $R,
                4
            ).Formula = $Formulas[$Row.kpi_id]
        }
        else {
            Require (
                $Row.kpi_id -in @(
                    "KPI-011",
                    "KPI-012",
                    "KPI-013"
                )
            ) "Unexpected KPI definition."

            $KpiSheet.Cells.Item(
                $R,
                4
            ).Value2 = "N/A"
        }

        $Formula = '=IF(D{0}="N/A",IF(C{0}="N/A","PASS","FAIL"),IF(ISNUMBER(C{0}),IF(ABS(D{0}-C{0})<=0.005001,"PASS","FAIL"),"FAIL"))' -f $R

        $KpiSheet.Cells.Item(
            $R,
            5
        ).Formula = $Formula

        $KpiSheet.Cells.Item(
            $R,
            6
        ).Value2 = $Row.unit

        $KpiSheet.Cells.Item(
            $R,
            7
        ).Value2 = $Row.interpretation

        if ($R % 2 -eq 0) {
            $KpiSheet.Range(
                "A${R}:G${R}"
            ).Interior.Color = $LightGray
        }

        $R++
    }

    $PassFormat = $KpiSheet.Range(
        "E5:E18"
    ).FormatConditions.Add(
        1, 3, '="PASS"'
    )

    $PassFormat.Interior.Color = $Green

    $FailFormat = $KpiSheet.Range(
        "E5:E18"
    ).FormatConditions.Add(
        1, 3, '="FAIL"'
    )

    $FailFormat.Interior.Color = $Red

    $KpiSheet.Range("A:A").ColumnWidth = 14
    $KpiSheet.Range("B:B").ColumnWidth = 35
    $KpiSheet.Range("C:E").ColumnWidth = 19
    $KpiSheet.Range("F:F").ColumnWidth = 18
    $KpiSheet.Range("G:G").ColumnWidth = 55
    $KpiSheet.Range("A4:G18").WrapText = $true
    $KpiSheet.Range("A4:G18").Rows.AutoFit() | Out-Null

    # ==================================================
    # 6. NATIVE PIVOTTABLES
    # ==================================================

    Add-Title `
        $PivotSheet `
        "A1:H2" `
        "Pivot Analysis | Market, Trust and Features"

    $PivotSheet.Range("A3").Value2 = "Event listings by category and platform"

    $Pivot1 = New-Pivot `
        $PivotSheet `
        "tblEvents" `
        "A4" `
        "ptEvents" `
        "category" `
        "platform_name" `
        "event_id"

    $PivotSheet.Range("A18").Value2 = "Reported incidents by issue type"

    $Pivot2 = New-Pivot `
        $PivotSheet `
        "tblIncidents" `
        "A19" `
        "ptIncidents" `
        "issue_type" `
        "" `
        "incident_id"

    $PivotSheet.Range("A35").Value2 = "Feature assessments by platform and status"

    $Pivot3 = New-Pivot `
        $PivotSheet `
        "tblFeatures" `
        "A36" `
        "ptFeatures" `
        "platform_name" `
        "available" `
        "feature"

    $PivotSheet.Range("A:H").Columns.AutoFit() | Out-Null
    $PivotSheet.Range("A:A").ColumnWidth = 33

    Require (
        $PivotSheet.PivotTables().Count -eq 3
    ) "PivotTable creation failed."

    # ==================================================
    # 7. METHODOLOGY AND RESEARCH NOTES
    # ==================================================

    $Notes = New-Sheet "Research Notes"

    Add-Title `
        $Notes `
        "A1:D2" `
        "Research Methodology and Limitations"

    $NoteRows = @(
        @(
            "Research scope",
            "Independent Bangladesh event ticketing portfolio study using collected public listings, prices, reported incidents and feature documentation."
        ),
        @(
            "Sampling",
            "Non-random public evidence sample. Results are exploratory and are not market-wide estimates."
        ),
        @(
            "Observed listings",
            "Platform-specific listing records are not necessarily unique real-world events or completed events."
        ),
        @(
            "Platform filter",
            "Dashboard listing counts retain all collected records. Attribution-review flags are available in the Events worksheet."
        ),
        @(
            "Listed prices",
            "Prices may include individual tickets, bundles, workshops and registration offerings. Means and medians are descriptive."
        ),
        @(
            "Missing service fees",
            "Blank fees mean no supported fee value was collected. Blank fees must not be interpreted as zero."
        ),
        @(
            "Incident association",
            "Selected-platform incident counts include mapped registered-platform associations only. Association is not proof of responsibility."
        ),
        @(
            "Unknown features",
            "Unknown is an evidence limitation and does not establish that a feature is unavailable."
        ),
        @(
            "Customer reviews",
            "No eligible event-related app reviews were collected. Review-dependent KPIs are not available."
        ),
        @(
            "Source traceability",
            "Traceability confirms a source relationship and field evidence reference, not the factual accuracy of all claims."
        ),
        @(
            "Source audit",
            "Complete factual source re-verification remains incomplete. Existing source review flags are preserved."
        ),
        @(
            "Data refresh",
            "This workbook contains imported CSV snapshots. Re-run the Phase 06 generator after a validated dataset update."
        ),
        @(
            "KPI validation",
            "Excel formulas are compared against SQL results. Traceability uses the Python-generated coverage summary. Review KPI availability is validated against the empty review dataset."
        ),
        @(
            "Date fields",
            "Source and event dates retain sortable ISO date text. Exact retrieval timestamps are not invented."
        ),
        @(
            "Excluded claims",
            "No market share, transaction revenue, ticket sales volume, platform failure rates or population-level causal conclusions."
        )
    )

    $R = 4

    foreach ($Note in $NoteRows) {
        $Notes.Cells.Item(
            $R,
            1
        ).Value2 = $Note[0]

        $Notes.Cells.Item(
            $R,
            2
        ).Value2 = $Note[1]

        $R++
    }

    $Notes.Range("A:A").ColumnWidth = 28
    $Notes.Range("B:B").ColumnWidth = 95
    $Notes.Range("A4:A18").Font.Bold = $true
    $Notes.Range("A4:B18").WrapText = $true
    $Notes.Range("A4:B18").Rows.AutoFit() | Out-Null

    # ==================================================
    # 8. VERIFY FORMULAS AND FILTER BEHAVIOR
    # ==================================================

    $Excel.CalculateFullRebuild()

    $Reconciliation = @()

    for ($R = 5; $R -le 18; $R++) {
        $Status = [string]$KpiSheet.Cells.Item(
            $R, 5
        ).Value2

        Require (
            $Status -eq "PASS"
        ) "Excel KPI reconciliation failed at row $R."

        $Reconciliation += [pscustomobject]@{
            kpi_id = $KpiSheet.Cells.Item($R, 1).Value2
            sql_value = $KpiSheet.Cells.Item($R, 3).Value2
            excel_value = $KpiSheet.Cells.Item($R, 4).Value2
            status = $Status
        }
    }

    $FilterResults = @()

    foreach ($Selection in @("All") + $PlatformNames) {
        $Dashboard.Range("B3").Value2 = $Selection

        $Excel.CalculateFull()

        if ($Selection -eq "All") {
            $ExpectedEvents = @($Events)
            $ExpectedPrices = @($Prices)
            $ExpectedIncidents = @($Incidents)
            $ExpectedFeatures = @($Features)
        }
        else {
            $ExpectedEvents = @(
                $Events | Where-Object {
                    $_.platform_name -eq $Selection
                }
            )

            $ExpectedPrices = @(
                $Prices | Where-Object {
                    $_.platform_name -eq $Selection
                }
            )

            $ExpectedIncidents = @(
                $Incidents | Where-Object {
                    $_.registered_platform -eq $Selection
                }
            )

            $ExpectedFeatures = @(
                $Features | Where-Object {
                    $_.platform_name -eq $Selection
                }
            )
        }

        $ExpectedPriced = @(
            $ExpectedEvents | Where-Object {
                $_.has_price -eq 1
            }
        ).Count

        $ExpectedAvailable = @(
            $ExpectedFeatures | Where-Object {
                $_.available -eq "Y"
            }
        ).Count

        $ExpectedUnknown = @(
            $ExpectedFeatures | Where-Object {
                $_.available -eq "Unknown"
            }
        ).Count

        $ExpectedFees = @(
            $ExpectedPrices | Where-Object {
                $_.service_fee_bdt -ne ""
            }
        ).Count

        Assert-Close `
            $Dashboard.Range("B6").Value2 `
            $ExpectedEvents.Count `
            "$Selection event count"

        Assert-Close `
            $Dashboard.Range("B7").Value2 `
            $ExpectedPriced `
            "$Selection priced events"

        Assert-Close `
            $Dashboard.Range("B9").Value2 `
            $ExpectedPrices.Count `
            "$Selection offering count"

        Assert-Close `
            $Dashboard.Range("B11").Value2 `
            $ExpectedFees `
            "$Selection documented fees"

        Assert-Close `
            $Dashboard.Range("E6").Value2 `
            $ExpectedIncidents.Count `
            "$Selection incident count"

        Assert-Close `
            $Dashboard.Range("E7").Value2 `
            $ExpectedFeatures.Count `
            "$Selection feature count"

        Assert-Close `
            $Dashboard.Range("E8").Value2 `
            $ExpectedAvailable `
            "$Selection documented features"

        Assert-Close `
            $Dashboard.Range("E9").Value2 `
            $ExpectedUnknown `
            "$Selection unknown features"

        if ($ExpectedEvents.Count -gt 0) {
            Assert-Close `
                $Dashboard.Range("B8").Value2 `
                ($ExpectedPriced / $ExpectedEvents.Count) `
                "$Selection pricing coverage"
        }

        if ($ExpectedFeatures.Count -gt 0) {
            Assert-Close `
                $Dashboard.Range("E10").Value2 `
                (($ExpectedFeatures.Count - $ExpectedUnknown) / $ExpectedFeatures.Count) `
                "$Selection feature completeness"
        }

        if ($ExpectedPrices.Count -gt 0) {
            $Mean = (
                $ExpectedPrices |
                ForEach-Object {
                    [double]::Parse($_.price_bdt, $Culture)
                } |
                Measure-Object -Average
            ).Average

            Assert-Close `
                $Dashboard.Range("B10").Value2 `
                $Mean `
                "$Selection mean price"
        }
        else {
            Require (
                $Dashboard.Range("B10").Value2 -eq "N/A"
            ) "Unavailable mean price is not N/A."
        }

        $FilterResults += [pscustomobject]@{
            selection = $Selection
            event_listings = $ExpectedEvents.Count
            priced_events = $ExpectedPriced
            ticket_offerings = $ExpectedPrices.Count
            incident_records = $ExpectedIncidents.Count
            feature_assessments = $ExpectedFeatures.Count
            status = "PASS"
        }
    }

    $Dashboard.Range("B3").Value2 = "All"
    $Excel.CalculateFullRebuild()

    Require (
        $Dashboard.ChartObjects().Count -eq 2
    ) "Dashboard chart count mismatch."

    foreach ($Sheet in $Book.Worksheets) {
        $WorkbookSheets += [string]$Sheet.Name

        $Sheet.Activate()
        $Excel.ActiveWindow.DisplayGridlines = $false
    }

    $Dashboard.Activate()
    $Excel.ActiveWindow.Zoom = 85
    $Dashboard.Range("B3").Select()

    # ==================================================
    # 9. SAVE VERIFIED WORKBOOK
    # ==================================================

    $Report = [ordered]@{
        generated_at = (
            [datetime]::UtcNow.ToString("o")
        )
        status = "PASS"
        workbook = "Bangladesh-Event-Ticketing-Analysis.xlsx"
        worksheets = $WorkbookSheets
        worksheet_count = $Book.Worksheets.Count
        native_pivot_tables = $PivotSheet.PivotTables().Count
        dashboard_charts = $Dashboard.ChartObjects().Count
        excel_sql_kpis_reconciled = $Reconciliation.Count
        dashboard_filter_states_verified = $FilterResults.Count
        formula_recalculation_completed = $true
        source_content_reverified = $false
        power_query_connection_created = $false
        input_data_modified = $false
        workbook_data_mode = "Imported validated CSV snapshots"
    }

    $Book.SaveAs($TempPath, 51)
    $Book.Close($false)

    Move-Item `
        -LiteralPath $TempPath `
        -Destination $WorkbookPath `
        -Force

    $Reconciliation | Export-Csv `
        (Join-Path $Output "excel_sql_kpi_reconciliation.csv") `
        -NoTypeInformation `
        -Encoding UTF8

    $FilterResults | Export-Csv `
        (Join-Path $Output "dashboard_filter_validation.csv") `
        -NoTypeInformation `
        -Encoding UTF8

    $Report | ConvertTo-Json -Depth 6 |
        Set-Content `
            -LiteralPath (Join-Path $Output "phase_06_excel_report.json") `
            -Encoding UTF8

    Write-Output ""
    Write-Output "Excel workbook creation: PASSED"
    Write-Output "Excel-to-SQL KPI reconciliation: PASSED"
    Write-Output "Dashboard filter validation: PASSED"
    Write-Output "Native PivotTables: 3"
    Write-Output "Dashboard charts: 2"
    Write-Output "Phase 06 execution: PASSED"
    Write-Output "Workbook: $WorkbookPath"
}
finally {
    if ($null -ne $Book) {
        try {
            $Book.Close($false)
        }
        catch {}

        [void][Runtime.InteropServices.Marshal]::ReleaseComObject(
            $Book
        )
    }

    if ($null -ne $Excel) {
        $Excel.Quit()

        [void][Runtime.InteropServices.Marshal]::ReleaseComObject(
            $Excel
        )
    }

    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()

    if (Test-Path -LiteralPath $TempPath) {
        Remove-Item -LiteralPath $TempPath -Force
    }
}

