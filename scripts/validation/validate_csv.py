import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]

SCHEMAS = {
    "events.csv": (
        "event_id,platform,event_name,category,city,venue,"
        "event_date,date_collected,source_url"
    ).split(","),
    "ticket_tiers.csv": (
        "tier_id,event_id,tier_name,tier_type,price_bdt,sold_out"
    ).split(","),
    "incidents.csv": (
        "incident_id,incident_date,platform,event_name,issue_type,"
        "description,severity,source_name,source_url"
    ).split(","),
    "platform_features.csv": (
        "platform,feature,available,evidence_url,date_checked"
    ).split(","),
}

EVENT_CATEGORIES = {
    "Concert",
    "Comedy",
    "Tech & Business",
    "Sports",
    "Theater & Culture",
    "Festival",
    "Other",
}

TIER_TYPES = {
    "Early Bird",
    "Student",
    "General",
    "VIP",
    "VVIP",
    "Group",
    "Other",
}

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

SEVERITIES = {"Low", "Medium", "High", "Critical"}

AVAILABILITY = {"Y", "N", "Unknown"}

FEATURES = {
    "bKash Payment",
    "Nagad Payment",
    "Card Payment (SSLCommerz)",
    "Interactive Seat Map",
    "QR Code E-Ticket",
    "Guest Checkout (No Login)",
    "Dedicated Buyer Mobile App",
    "Gate Scanner App",
    "In-App Refund Workflow",
    "Ticket Transferability",
    "Mandatory Photo ID Policy",
    "2FA / Account Security",
}

OPTIONAL_FIELDS = {
    "events.csv": {"venue"},
    "ticket_tiers.csv": set(),
    "incidents.csv": {"incident_date", "event_name"},
    "platform_features.csv": set(),
}

ID_PATTERNS = {
    "events.csv": ("event_id", r"EVT_[0-9]{4,}"),
    "ticket_tiers.csv": ("tier_id", r"TIER_[0-9]{4,}"),
    "incidents.csv": ("incident_id", r"INC[0-9]{3,}"),
}


def parse_iso_date(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return None

    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def is_valid_url(value):
    try:
        parsed = urlsplit(value)

        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.hostname)
            and not any(char.isspace() for char in value)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


def is_valid_price(value):
    if not re.fullmatch(r"[0-9]{1,10}", value):
        return False

    return 0 <= int(value) <= 2147483647


def normalize(value):
    return " ".join(value.strip().casefold().split())


def read_dataset(path, dataset, add_issue):
    rows = []

    if not path.is_file():
        add_issue(
            dataset, None, None, "ERROR",
            "MISSING_FILE", "Required CSV file was not found."
        )
        return rows

    try:
        with path.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            reader = csv.DictReader(file, strict=True)

            if reader.fieldnames != SCHEMAS[dataset]:
                add_issue(
                    dataset, 1, None, "ERROR",
                    "INVALID_HEADER",
                    "CSV headers do not match the required schema."
                )
                return rows

            for row in reader:
                line = reader.line_num

                if None in row or any(
                    value is None for value in row.values()
                ):
                    add_issue(
                        dataset, line, None, "ERROR",
                        "INVALID_ROW_LENGTH",
                        "Row contains missing or additional columns."
                    )
                    continue

                rows.append((line, row))

    except (UnicodeError, csv.Error, OSError):
        add_issue(
            dataset, None, None, "ERROR",
            "READ_ERROR",
            "File could not be read as a valid UTF-8 CSV."
        )
        return rows

    if not rows:
        add_issue(
            dataset, None, None, "ERROR",
            "EMPTY_DATASET",
            "No structurally readable data rows were found."
        )

    return rows


def check_domain(dataset, line, row, field, allowed, add_issue):
    if row[field] not in allowed:
        add_issue(
            dataset, line, field, "ERROR",
            "INVALID_DOMAIN",
            "Value is outside the allowed domain."
        )


def check_date(
    dataset, line, row, field, minimum, maximum, add_issue
):
    parsed = parse_iso_date(row[field])

    if parsed is None:
        add_issue(
            dataset, line, field, "ERROR",
            "INVALID_DATE", "Expected a valid YYYY-MM-DD date."
        )
        return

    if not minimum <= parsed <= maximum:
        add_issue(
            dataset, line, field, "ERROR",
            "DATE_OUT_OF_RANGE",
            "Date is outside the permitted research period."
        )


def check_links(event_ids, tier_rows, add_issue):
    for line, row in tier_rows:
        if row["event_id"] not in event_ids:
            add_issue(
                "ticket_tiers.csv", line, "event_id", "ERROR",
                "ORPHAN_FOREIGN_KEY",
                "Ticket tier references a missing event."
            )


def check_feature_coverage(rows, add_issue):
    platform_features = defaultdict(set)
    first_lines = {}

    for line, row in rows:
        platform = normalize(row["platform"])

        if not platform:
            continue

        platform_features[platform].add(row["feature"])
        first_lines.setdefault(platform, line)

    for platform, observed in platform_features.items():
        missing = FEATURES - observed

        if missing:
            add_issue(
                "platform_features.csv",
                first_lines[platform],
                "feature",
                "ERROR",
                "INCOMPLETE_FEATURE_MATRIX",
                f"Missing standardized features: {', '.join(sorted(missing))}"
            )


def validate(input_dir):
    issues = []
    data = {}
    today = date.today()

    def add_issue(
        dataset, line, field, severity, rule, message
    ):
        issues.append({
            "dataset": dataset,
            "line": line,
            "field": field,
            "severity": severity,
            "rule": rule,
            "message": message,
        })

    for dataset in SCHEMAS:
        data[dataset] = read_dataset(
            input_dir / dataset, dataset, add_issue
        )

    for dataset, rows in data.items():
        seen_keys = set()

        for line, row in rows:
            for field, value in row.items():
                if (
                    field not in OPTIONAL_FIELDS[dataset]
                    and not value.strip()
                ):
                    add_issue(
                        dataset, line, field, "ERROR",
                        "MISSING_REQUIRED_VALUE",
                        "Required field is empty."
                    )

                if value != value.strip():
                    add_issue(
                        dataset, line, field, "WARNING",
                        "EXTRA_WHITESPACE",
                        "Field contains leading or trailing whitespace."
                    )

            if dataset in ID_PATTERNS:
                field, pattern = ID_PATTERNS[dataset]
                key = row[field]

                if not re.fullmatch(pattern, key):
                    add_issue(
                        dataset, line, field, "ERROR",
                        "INVALID_IDENTIFIER",
                        "Identifier does not follow the required format."
                    )
            else:
                field = "platform,feature"
                key = (
                    normalize(row["platform"]),
                    normalize(row["feature"]),
                )

            if key in seen_keys:
                add_issue(
                    dataset, line, field, "ERROR",
                    "DUPLICATE_PRIMARY_KEY",
                    "Primary key has already been observed."
                )

            seen_keys.add(key)

            url_field = {
                "events.csv": "source_url",
                "incidents.csv": "source_url",
                "platform_features.csv": "evidence_url",
            }.get(dataset)

            if url_field and not is_valid_url(row[url_field]):
                add_issue(
                    dataset, line, url_field, "ERROR",
                    "INVALID_SOURCE_URL",
                    "Source URL does not have a valid HTTP(S) format."
                )

            if dataset == "events.csv":
                check_domain(
                    dataset, line, row, "category",
                    EVENT_CATEGORIES, add_issue
                )

                check_date(
                    dataset, line, row, "event_date",
                    date(2023, 1, 1),
                    date(2026, 12, 31),
                    add_issue
                )

                check_date(
                    dataset, line, row, "date_collected",
                    date(2023, 1, 1), today, add_issue
                )

                if not row["venue"].strip():
                    add_issue(
                        dataset, line, "venue", "WARNING",
                        "MISSING_VENUE",
                        "Event venue requires review."
                    )

            elif dataset == "ticket_tiers.csv":
                check_domain(
                    dataset, line, row, "tier_type",
                    TIER_TYPES, add_issue
                )

                check_domain(
                    dataset, line, row, "sold_out",
                    AVAILABILITY, add_issue
                )

                if not is_valid_price(row["price_bdt"]):
                    add_issue(
                        dataset, line, "price_bdt", "ERROR",
                        "INVALID_PRICE",
                        "Price must be a non-negative BDT integer."
                    )

            elif dataset == "incidents.csv":
                check_domain(
                    dataset, line, row, "issue_type",
                    ISSUE_TYPES, add_issue
                )

                check_domain(
                    dataset, line, row, "severity",
                    SEVERITIES, add_issue
                )

                if row["incident_date"].strip():
                    check_date(
                        dataset, line, row, "incident_date",
                        date(2022, 1, 1),
                        min(today, date(2026, 12, 31)),
                        add_issue
                    )
                else:
                    add_issue(
                        dataset, line, "incident_date", "WARNING",
                        "UNKNOWN_OCCURRENCE_DATE",
                        "Exact occurrence date requires evidence review."
                    )

            elif dataset == "platform_features.csv":
                check_domain(
                    dataset, line, row, "feature",
                    FEATURES, add_issue
                )

                check_domain(
                    dataset, line, row, "available",
                    AVAILABILITY, add_issue
                )

                check_date(
                    dataset, line, row, "date_checked",
                    date(2023, 1, 1), today, add_issue
                )

    event_ids = {
        row["event_id"]
        for _, row in data["events.csv"]
    }

    check_links(
        event_ids,
        data["ticket_tiers.csv"],
        add_issue
    )

    check_feature_coverage(
        data["platform_features.csv"],
        add_issue
    )

    event_signatures = set()

    for line, row in data["events.csv"]:
        signature = (
            normalize(row["platform"]),
            normalize(row["event_name"]),
            row["event_date"],
            normalize(row["city"]),
            normalize(row["venue"]),
        )

        if signature in event_signatures:
            add_issue(
                "events.csv", line, "event_name", "WARNING",
                "POTENTIAL_DUPLICATE_EVENT",
                "Similar event listing requires manual review."
            )

        event_signatures.add(signature)

    tier_signatures = set()

    for line, row in data["ticket_tiers.csv"]:
        signature = (
            row["event_id"],
            normalize(row["tier_name"]),
            row["price_bdt"],
        )

        if signature in tier_signatures:
            add_issue(
                "ticket_tiers.csv", line, "tier_name", "WARNING",
                "POTENTIAL_DUPLICATE_TIER",
                "Similar ticket offering requires manual review."
            )

        tier_signatures.add(signature)

    severity_counts = Counter(
        issue["severity"] for issue in issues
    )

    error_count = severity_counts["ERROR"]
    warning_count = severity_counts["WARNING"]

    if error_count:
        status = "FAIL"
    elif warning_count:
        status = "PASS_WITH_WARNINGS"
    else:
        status = "PASS"

    dataset_summary = {}

    for dataset, rows in data.items():
        dataset_issues = [
            issue for issue in issues
            if issue["dataset"] == dataset
        ]

        dataset_summary[dataset] = {
            "rows_parsed": len(rows),
            "errors": sum(
                issue["severity"] == "ERROR"
                for issue in dataset_issues
            ),
            "warnings": sum(
                issue["severity"] == "WARNING"
                for issue in dataset_issues
            ),
        }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "validation_scope": "CSV structural and domain validation",
        "status": status,
        "source_content_verified": False,
        "total_rows_parsed": sum(
            len(rows) for rows in data.values()
        ),
        "total_errors": error_count,
        "total_warnings": warning_count,
        "datasets": dataset_summary,
        "issues": issues,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Validate Bangladesh event ticketing CSV datasets."
    )

    parser.add_argument(
        "--input-dir",
        type=Path,
        default=ROOT / "data" / "raw",
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=ROOT / "reports" / "data_quality_report.json",
    )

    args = parser.parse_args()
    report = validate(args.input_dir)

    args.report.parent.mkdir(parents=True, exist_ok=True)

    args.report.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Validation status: {report['status']}")
    print(f"Rows parsed: {report['total_rows_parsed']}")
    print(f"Errors: {report['total_errors']}")
    print(f"Warnings: {report['total_warnings']}")
    print(f"Report: {args.report}")

    return 1 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
