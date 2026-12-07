import csv
import json
import re
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
BATCH_DIR = RAW / "incident_batches"

OUTPUT = RAW / "incidents.csv"
EVIDENCE = RAW / "incident_evidence.csv"
REPORT = ROOT / "reports" / "incident_ingestion_report.json"

INCIDENT_COLUMNS = [
    "incident_id",
    "incident_date",
    "platform",
    "event_name",
    "issue_type",
    "description",
    "severity",
    "source_name",
    "source_url",
]

EXTRA_COLUMNS = [
    "reported_on",
    "verification_status",
    "date_checked",
]

BATCH_COLUMNS = INCIDENT_COLUMNS + EXTRA_COLUMNS

EVIDENCE_COLUMNS = [
    "incident_id",
    "reported_on",
    "verification_status",
    "date_checked",
    "source_url",
]

ISSUE_TYPES = {
    "Data Breach",
    "Refund Dispute",
    "Black Market",
    "Fake Tickets",
    "Cancellation / Postponement",
    "Ticket Scam",
    "Cyberattack / Outage",
    "Gatecrashing / Security",
    "Other",
}

SEVERITIES = {
    "Low",
    "Medium",
    "High",
    "Critical",
}

VERIFICATION_STATUSES = {
    "Reported",
    "Alleged",
    "Confirmed",
}


def read_csv(path, columns):
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file, strict=True)

        if reader.fieldnames != columns:
            raise ValueError(f"Invalid headers: {path}")

        rows = []

        for row in reader:
            if None in row or any(
                value is None for value in row.values()
            ):
                raise ValueError(
                    f"Malformed row: {path}, "
                    f"line {reader.line_num}"
                )

            rows.append({
                key: value.strip()
                for key, value in row.items()
            })

        return rows


def write_csv(path, columns, rows):
    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    temporary = path.with_suffix(".csv.tmp")

    with temporary.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=columns
        )
        writer.writeheader()
        writer.writerows(rows)

    temporary.replace(path)


def parse_date(value):
    if not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}", value
    ):
        raise ValueError(
            f"Invalid date format: {value}"
        )

    return date.fromisoformat(value)


def normalize(value):
    return " ".join(
        value.casefold().strip().split()
    )


def validate_incident(row):
    optional = {
        "incident_date",
        "event_name",
    }

    for field in BATCH_COLUMNS:
        if field not in optional and not row[field]:
            raise ValueError(
                f"Missing required field: {field}"
            )

    if not re.fullmatch(
        r"INC[0-9]{3,}",
        row["incident_id"]
    ):
        raise ValueError("Invalid incident ID.")

    if int(row["incident_id"][3:]) < 1:
        raise ValueError("Invalid incident ID sequence.")

    if row["issue_type"] not in ISSUE_TYPES:
        raise ValueError("Invalid issue type.")

    if row["severity"] not in SEVERITIES:
        raise ValueError("Invalid severity.")

    if row["verification_status"] not in VERIFICATION_STATUSES:
        raise ValueError("Invalid verification status.")

    reported_on = parse_date(
        row["reported_on"]
    )

    checked_on = parse_date(
        row["date_checked"]
    )

    if not (
        date(2022, 1, 1)
        <= reported_on
        <= min(date.today(), date(2026, 12, 31))
    ):
        raise ValueError("Reporting date outside research scope.")

    if row["incident_date"]:
        incident_date = parse_date(
            row["incident_date"]
        )

        if not (
            date(2022, 1, 1)
            <= incident_date
            <= reported_on
        ):
            raise ValueError("Invalid incident chronology.")

    if not reported_on <= checked_on <= date.today():
        raise ValueError("Invalid source verification date.")

    url = urlsplit(row["source_url"])

    if (
        url.scheme not in {"http", "https"}
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or any(
            char.isspace()
            for char in row["source_url"]
        )
    ):
        raise ValueError("Invalid source URL.")


def main():
    batches = sorted(
        BATCH_DIR.glob("incident_batch_*.csv")
    )

    if not batches:
        raise FileNotFoundError(
            "No incident batches found."
        )

    incidents = {}
    signatures = set()

    for batch in batches:
        for row in read_csv(
            batch, BATCH_COLUMNS
        ):
            validate_incident(row)

            incident_id = row["incident_id"]

            if incident_id in incidents:
                raise ValueError(
                    f"Duplicate incident ID: {incident_id}"
                )

            signature = (
                normalize(row["event_name"]),
                row["issue_type"],
                row["incident_date"],
                row["source_url"],
                normalize(row["description"]),
            )

            if signature in signatures:
                raise ValueError(
                    f"Duplicate incident observation: "
                    f"{incident_id}"
                )

            signatures.add(signature)
            incidents[incident_id] = row

    rows = sorted(
        incidents.values(),
        key=lambda row: int(
            row["incident_id"][3:]
        ),
    )

    if not rows:
        raise ValueError(
            "Incident dataset is empty."
        )

    incident_rows = [
        {
            field: row[field]
            for field in INCIDENT_COLUMNS
        }
        for row in rows
    ]

    evidence_rows = [
        {
            field: row[field]
            for field in EVIDENCE_COLUMNS
        }
        for row in rows
    ]

    if OUTPUT.exists():
        existing = read_csv(
            OUTPUT, INCIDENT_COLUMNS
        )

        new_lookup = {
            row["incident_id"]: row
            for row in incident_rows
        }

        for row in existing:
            if new_lookup.get(
                row["incident_id"]
            ) != row:
                raise ValueError(
                    "Existing incident differs from source batches: "
                    f"{row['incident_id']}"
                )

    write_csv(
        OUTPUT,
        INCIDENT_COLUMNS,
        incident_rows
    )

    write_csv(
        EVIDENCE,
        EVIDENCE_COLUMNS,
        evidence_rows
    )

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": "PASS",
        "scope": "Local incident batch ingestion",
        "live_source_verification_performed": False,
        "batch_files": [
            path.name for path in batches
        ],
        "total_incidents": len(rows),
        "unique_primary_sources": len({
            row["source_url"]
            for row in rows
        }),
        "missing_exact_incident_dates": sum(
            not row["incident_date"]
            for row in rows
        ),
        "unknown_platform_records": sum(
            row["platform"] == "Unknown"
            for row in rows
        ),
        "issue_type_counts": dict(
            Counter(
                row["issue_type"]
                for row in rows
            )
        ),
        "severity_counts": dict(
            Counter(
                row["severity"]
                for row in rows
            )
        ),
        "verification_status_counts": dict(
            Counter(
                row["verification_status"]
                for row in rows
            )
        ),
        "reporting_year_counts": dict(
            Counter(
                row["reported_on"][:4]
                for row in rows
            )
        ),
    }

    REPORT.parent.mkdir(
        parents=True, exist_ok=True
    )

    REPORT.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8",
    )

    print("Incident ingestion: PASSED")
    print(f"Batch files: {len(batches)}")
    print(f"Total incidents: {len(rows)}")
    print(f"Evidence records: {len(evidence_rows)}")
    print(
        "Unique primary sources:",
        report["unique_primary_sources"]
    )
    print(
        "Missing exact incident dates:",
        report["missing_exact_incident_dates"]
    )


if __name__ == "__main__":
    main()
