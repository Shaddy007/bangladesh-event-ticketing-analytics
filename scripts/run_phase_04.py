import csv
import getpass
import json
import os
import re
import tempfile
import time

from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg import sql


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql" / "analysis"
REPORTS = ROOT / "reports"
OUTPUT = REPORTS / "sql-analysis"

DB_NAME = os.getenv(
    "TICKETING_DB",
    "bangladesh_event_ticketing"
)

CONTEXT_TABLES = {
    "event_context": {
        "filename": "event_analysis_context.csv",
        "columns": [
            "event_id",
            "date_review_required",
            "venue_review_required",
            "platform_review_required",
            "duplicate_review_required",
            "review_required"
        ]
    },
    "price_context": {
        "filename": "ticket_price_analysis_context.csv",
        "columns": [
            "tier_id",
            "event_id",
            "offering_kind",
            "individual_comparison_candidate",
            "listed_price_bdt"
        ]
    },
    "incident_context": {
        "filename": "incident_platform_context.csv",
        "columns": [
            "incident_id",
            "reported_platform",
            "registered_platform_id",
            "platform_role"
        ]
    }
}

EXPECTED_TABLES = {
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
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


def write_csv(path, columns, rows):
    with path.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)


def read_phase_03_report():
    path = REPORTS / "phase_03_etl_report.json"

    require(
        path.exists(),
        "Phase 03 report is missing."
    )

    report = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    require(
        report.get("etl_status") == "PASS",
        "Phase 03 ETL did not pass."
    )

    require(
        report.get("database_reconciled") is True,
        "Phase 03 database reconciliation is incomplete."
    )

    require(
        report.get("database_load_status") == "PASS",
        "Phase 03 database load did not pass."
    )

    require(
        report.get("database_name") == DB_NAME,
        "Phase 03 report refers to a different database."
    )

    counts = report["database_table_counts"]

    require(
        set(counts) == EXPECTED_TABLES,
        "Unexpected Phase 03 database table inventory."
    )

    return report


def verify_database(connection, phase_03):
    expected = phase_03["database_table_counts"]

    current_database = connection.execute(
        "SELECT current_database()"
    ).fetchone()[0]

    require(
        current_database == DB_NAME,
        "Connected to the wrong database."
    )

    available = connection.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'ticketing'
          AND table_type = 'BASE TABLE'
        """
    ).fetchall()

    tables = {row[0] for row in available}

    require(
        tables == EXPECTED_TABLES,
        "Database schema does not match Phase 03."
    )

    actual = {}

    for table in sorted(EXPECTED_TABLES):
        identifier = sql.Identifier(
            "ticketing",
            table
        )

        count = connection.execute(
            sql.SQL(
                "SELECT COUNT(*) FROM {}"
            ).format(identifier)
        ).fetchone()[0]

        require(
            count == expected[table],
            f"Database count mismatch: {table}"
        )

        csv_rows = read_csv(
            PROCESSED / f"{table}.csv"
        )

        require(
            len(csv_rows) == count,
            f"Processed CSV count mismatch: {table}"
        )

        actual[table] = count

    print("Phase 03 database count verification: PASSED")

    return actual


def load_context_tables(connection):
    for table, config in CONTEXT_TABLES.items():
        columns = config["columns"]

        path = PROCESSED / config["filename"]
        rows = read_csv(path)

        require(
            bool(rows),
            f"Empty analytical context: {path}"
        )

        primary_key = columns[0]
        keys = [row[primary_key] for row in rows]

        require(
            all(keys)
            and len(keys) == len(set(keys)),
            f"Invalid context key: {table}"
        )

        definitions = sql.SQL(", ").join(
            sql.SQL("{} TEXT{}").format(
                sql.Identifier(column),
                sql.SQL(" PRIMARY KEY")
                if column == primary_key
                else sql.SQL("")
            )
            for column in columns
        )

        connection.execute(
            sql.SQL(
                "CREATE TEMP TABLE {} ({})"
            ).format(
                sql.Identifier(table),
                definitions
            )
        )

        column_sql = sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        )

        statement = sql.SQL(
            "COPY {} ({}) FROM STDIN"
        ).format(
            sql.Identifier("pg_temp", table),
            column_sql
        )

        with connection.cursor() as cursor:
            with cursor.copy(statement) as copy:
                for row in rows:
                    copy.write_row([
                        row[column] or None
                        for column in columns
                    ])

        print(
            f"Context loaded: {table} "
            f"({len(rows)} rows)"
        )


def validate_context(connection):
    checks = {
        "event_context_mismatches": """
            SELECT COUNT(*)
            FROM ticketing.events e
            FULL OUTER JOIN pg_temp.event_context c
                ON e.event_id = c.event_id
            WHERE e.event_id IS NULL
               OR c.event_id IS NULL
        """,
        "price_context_mismatches": """
            SELECT COUNT(*)
            FROM ticketing.ticket_tiers t
            FULL OUTER JOIN pg_temp.price_context c
                ON t.tier_id = c.tier_id
            WHERE t.tier_id IS NULL
               OR c.tier_id IS NULL
               OR t.event_id IS DISTINCT FROM c.event_id
               OR t.price_bdt::numeric
                    IS DISTINCT FROM c.listed_price_bdt::numeric
        """,
        "incident_context_mismatches": """
            SELECT COUNT(*)
            FROM ticketing.incidents i
            FULL OUTER JOIN pg_temp.incident_context c
                ON i.incident_id = c.incident_id
            WHERE i.incident_id IS NULL
               OR c.incident_id IS NULL
               OR i.platform_id
                    IS DISTINCT FROM c.registered_platform_id
        """,
        "invalid_event_review_flags": """
            SELECT COUNT(*)
            FROM pg_temp.event_context
            WHERE date_review_required IS NULL
               OR date_review_required NOT IN ('Y', 'N')
               OR venue_review_required IS NULL
               OR venue_review_required NOT IN ('Y', 'N')
               OR platform_review_required IS NULL
               OR platform_review_required NOT IN ('Y', 'N')
               OR duplicate_review_required IS NULL
               OR duplicate_review_required NOT IN ('Y', 'N')
               OR review_required IS NULL
               OR review_required NOT IN ('Y', 'N')
        """,
        "invalid_comparison_flags": """
            SELECT COUNT(*)
            FROM pg_temp.price_context
            WHERE individual_comparison_candidate IS NULL
               OR individual_comparison_candidate
                    NOT IN ('Y', 'N')
               OR offering_kind IS NULL
        """
    }

    results = {}

    for name, statement in checks.items():
        value = connection.execute(
            statement
        ).fetchone()[0]

        results[name] = value

        require(
            value == 0,
            f"Context validation failed: {name}"
        )

    print("Analytical context validation: PASSED")

    return results


def create_views(connection):
    script = (
        SQL_DIR / "03_analytical_views.sql"
    ).read_text(encoding="utf-8-sig")

    connection.execute(script)

    checks = [
        ("v_events", "events"),
        ("v_prices", "ticket_tiers"),
        ("v_incidents", "incidents")
    ]

    for view, table in checks:
        view_count = connection.execute(
            sql.SQL(
                "SELECT COUNT(*) FROM {}"
            ).format(
                sql.Identifier(view)
            )
        ).fetchone()[0]

        table_count = connection.execute(
            sql.SQL(
                "SELECT COUNT(*) FROM {}"
            ).format(
                sql.Identifier("ticketing", table)
            )
        ).fetchone()[0]

        require(
            view_count == table_count,
            f"Analytical view row mismatch: {view}"
        )

    print("Analytical views: PASSED")


def parse_queries():
    path = SQL_DIR / "04_analytical_queries.sql"

    text = path.read_text(
        encoding="utf-8-sig"
    )

    pattern = re.compile(
        r"^-- (SQL-\d{3}): ([^\r\n]+)",
        re.MULTILINE
    )

    matches = list(pattern.finditer(text))
    queries = []

    for index, match in enumerate(matches):
        start = match.end()

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(text)
        )

        statement = text[start:end].strip()

        require(
            statement.upper().startswith(
                ("SELECT", "WITH")
            ),
            f"Unexpected query statement: {match.group(1)}"
        )

        queries.append({
            "query_id": match.group(1),
            "query_name": match.group(2).strip(),
            "statement": statement
        })

    expected = [
        f"SQL-{number:03d}"
        for number in range(1, 41)
    ]

    require(
        [q["query_id"] for q in queries] == expected,
        "SQL query IDs are missing or out of sequence."
    )

    return queries


def execute_queries(connection, queries, directory):
    results = []

    for query in queries:
        query_id = query["query_id"]

        slug = re.sub(
            r"[^a-z0-9]+",
            "_",
            query["query_name"].lower()
        ).strip("_")

        filename = (
            f"{query_id.lower()}_{slug}.csv"
        )

        started = time.perf_counter()

        with connection.cursor() as cursor:
            cursor.execute(
                query["statement"]
            )

            columns = [
                item.name
                for item in cursor.description
            ]

            rows = cursor.fetchall()

        elapsed_ms = round(
            (time.perf_counter() - started) * 1000,
            2
        )

        write_csv(
            directory / filename,
            columns,
            rows
        )

        if query_id == "SQL-040":
            write_csv(
                directory / "kpi_scorecard.csv",
                columns,
                rows
            )

        data_status = (
            "Rows returned"
            if rows
            else "No qualifying rows"
        )

        if query_id == "SQL-036" and rows:
            if rows[0][0] == 0:
                data_status = "Not evaluated - no eligible reviews"

        if query_id == "SQL-037" and not rows:
            data_status = "Not evaluated - no reviewed themes"

        results.append({
            "query_id": query_id,
            "query_name": query["query_name"],
            "execution_status": "PASS",
            "data_status": data_status,
            "rows_returned": len(rows),
            "execution_time_ms": elapsed_ms,
            "result_file": filename
        })

        print(
            f"{query_id}: PASSED | "
            f"{len(rows)} rows | "
            f"{elapsed_ms:.2f} ms"
        )

    return results


def validate_kpis(directory, counts):
    rows = read_csv(
        directory / "kpi_scorecard.csv"
    )

    lookup = {
        row["kpi_id"]: row
        for row in rows
    }

    require(
        len(rows) == 14
        and len(lookup) == 14,
        "Unexpected KPI scorecard size."
    )

    require(
        set(lookup) == {
            f"KPI-{number:03d}"
            for number in range(1, 15)
        },
        "Missing KPI definitions."
    )

    checks = {
        "KPI-001": counts["events"],
        "KPI-003": counts["ticket_tiers"],
        "KPI-008": counts["incidents"]
    }

    for kpi_id, expected in checks.items():
        actual = float(
            lookup[kpi_id]["metric_value"]
        )

        require(
            actual == expected,
            f"KPI count mismatch: {kpi_id}"
        )

    if counts["reviews"] == 0:
        for kpi_id in [
            "KPI-011",
            "KPI-012",
            "KPI-013"
        ]:
            require(
                lookup[kpi_id]["status"] == "N/A"
                and lookup[kpi_id]["metric_value"] == "",
                f"Unavailable review KPI contains a value: {kpi_id}"
            )

    print("KPI reconciliation: PASSED")

    return len(rows)


def main():
    phase_03 = read_phase_03_report()
    queries = parse_queries()

    REPORTS.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    password = getpass.getpass(
        "PostgreSQL password for postgres: "
    )

    with tempfile.TemporaryDirectory(
        prefix="phase04_",
        dir=REPORTS
    ) as temporary:

        staging = Path(temporary)

        with psycopg.connect(
            host="localhost",
            port=5432,
            dbname=DB_NAME,
            user="postgres",
            password=password
        ) as connection:

            counts = verify_database(
                connection,
                phase_03
            )

            load_context_tables(connection)

            context_checks = validate_context(
                connection
            )

            create_views(connection)

            # Session-local tables and views survive
            # this commit, but disappear at disconnect.
            connection.commit()

            connection.execute(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ READ ONLY"
            )

            connection.execute(
                "SET LOCAL statement_timeout = '60s'"
            )

            snapshot_counts = {}

            for table in sorted(EXPECTED_TABLES):
                snapshot_counts[table] = connection.execute(
                    sql.SQL(
                        "SELECT COUNT(*) FROM {}"
                    ).format(
                        sql.Identifier("ticketing", table)
                    )
                ).fetchone()[0]

            require(
                snapshot_counts == counts,
                "Database counts changed before analysis."
            )

            started = time.perf_counter()

            results = execute_queries(
                connection,
                queries,
                staging
            )

            kpi_count = validate_kpis(
                staging,
                counts
            )

            total_time = round(
                time.perf_counter() - started,
                3
            )

        require(
            len(results) == 40,
            "Incomplete SQL query execution."
        )

        manifest_columns = list(
            results[0].keys()
        )

        write_csv(
            staging / "query_execution_manifest.csv",
            manifest_columns,
            [
                [row[column] for column in manifest_columns]
                for row in results
            ]
        )

        report = {
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "PASS",
            "database_name": DB_NAME,
            "database_table_counts": counts,
            "analysis_transaction": "Repeatable Read, Read Only",
            "persistent_analysis_objects_created": False,
            "analytical_views": 4,
            "context_integrity_checks": context_checks,
            "queries_planned": len(queries),
            "queries_executed": len(results),
            "queries_passed": len(results),
            "queries_failed": 0,
            "queries_with_no_qualifying_rows": sum(
                row["rows_returned"] == 0
                for row in results
            ),
            "kpis_reconciled": kpi_count,
            "execution_time_seconds": total_time,
            "source_content_reverified": False,
            "results_are_exploratory": True
        }

        (staging / "phase_04_sql_report.json").write_text(
            json.dumps(
                report,
                indent=2
            ),
            encoding="utf-8"
        )

        for path in staging.iterdir():
            path.replace(
                OUTPUT / path.name
            )

    print()
    print("SQL analysis: PASSED")
    print("Queries executed:", len(results))
    print("Queries passed:", len(results))
    print("Queries failed: 0")
    print("KPIs reconciled:", kpi_count)
    print("Phase 04 execution: PASSED")
    print("Output directory:", OUTPUT)


if __name__ == "__main__":
    main()
