import csv
import json
import re
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
BATCH_DIR = RAW / "event_batches"
OUTPUT = RAW / "events.csv"
REPORT = ROOT / "reports" / "event_ingestion_report.json"

INPUT_COLUMNS = [
    "platform",
    "event_name",
    "category",
    "city",
    "venue",
    "event_date",
    "date_collected",
    "source_url",
]

OUTPUT_COLUMNS = ["event_id"] + INPUT_COLUMNS

CATEGORIES = {
    "Concert",
    "Comedy",
    "Tech & Business",
    "Sports",
    "Theater & Culture",
    "Festival",
    "Other",
}

PLATFORM_DOMAINS = {
    "Quicket": {"quicket.me", "quicket.com.bd"},
    "Tickify": {"tickify.live"},
    "Ticket Tomorrow": {"tickettomorrow.com.bd"},
    "Tickyto": {"tickyto.com"},
    "Shohoz": {"shohoz.com"},
}


def read_csv(path, expected_columns=None):
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file, strict=True)

        if (
            expected_columns is not None
            and reader.fieldnames != expected_columns
        ):
            raise ValueError(f"Invalid headers: {path}")

        rows = []

        for row in reader:
            if None in row or any(
                value is None for value in row.values()
            ):
                raise ValueError(
                    f"Malformed row in {path}, line {reader.line_num}"
                )

            rows.append(row)

        return rows


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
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


def normalize(value):
    return " ".join(value.strip().casefold().split())


def parse_date(value):
    if not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}", value
    ):
        raise ValueError(f"Invalid date format: {value}")

    return date.fromisoformat(value)


def validate_event(row, platforms):
    for field in INPUT_COLUMNS:
        if field != "venue" and not row[field].strip():
            raise ValueError(
                f"Missing required field: {field}"
            )

    if row["platform"] not in platforms:
        raise ValueError(
            f"Unregistered platform: {row['platform']}"
        )

    if row["category"] not in CATEGORIES:
        raise ValueError(
            f"Invalid category: {row['category']}"
        )

    event_date = parse_date(row["event_date"])
    collection_date = parse_date(row["date_collected"])

    if not (
        date(2023, 1, 1)
        <= event_date
        <= date(2026, 12, 31)
    ):
        raise ValueError("Event outside research period.")

    if not (
        date(2023, 1, 1)
        <= collection_date
        <= date.today()
    ):
        raise ValueError("Invalid collection date.")

    url = urlsplit(row["source_url"])

    if (
        url.scheme not in {"https", "http"}
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or any(c.isspace() for c in row["source_url"])
    ):
        raise ValueError("Invalid source URL.")

    hostname = url.hostname.removeprefix("www.")
    domains = PLATFORM_DOMAINS.get(row["platform"], set())

    if not any(
        hostname == domain
        or hostname.endswith("." + domain)
        for domain in domains
    ):
        raise ValueError("Source domain does not match platform.")

    if re.fullmatch(
        r"(test|demo|sample)( event)?",
        normalize(row["event_name"])
    ):
        raise ValueError("Possible test listing detected.")


def event_key(row):
    return (
        normalize(row["platform"]),
        normalize(row["event_name"]),
        row["event_date"],
        normalize(row["city"]),
        normalize(row["venue"]),
    )


def main():
    platforms = {
        row["platform_name"]
        for row in read_csv(RAW / "platforms.csv")
    }

    batch_files = sorted(
        BATCH_DIR.glob("batch_*.csv")
    )

    if not batch_files:
        raise FileNotFoundError("No event batches found.")

    events_by_url = {}
    signatures = {}
    existing_ids = set()
    next_id = 1
    duplicate_count = 0
    processed_count = 0

    if OUTPUT.exists():
        for row in read_csv(OUTPUT, OUTPUT_COLUMNS):
            validate_event(row, platforms)

            event_id = row["event_id"]

            if not re.fullmatch(
                r"EVT_\d{4,}", event_id
            ):
                raise ValueError("Invalid existing event ID.")

            if event_id in existing_ids:
                raise ValueError("Duplicate existing event ID.")

            if row["source_url"] in events_by_url:
                raise ValueError("Duplicate existing source URL.")

            key = event_key(row)

            if key in signatures:
                raise ValueError(
                    "Existing event signature requires review."
                )

            existing_ids.add(event_id)
            events_by_url[row["source_url"]] = row
            signatures[key] = row["source_url"]

            next_id = max(
                next_id,
                int(event_id.split("_")[1]) + 1
            )

    previous_count = len(events_by_url)
    new_count = 0

    for batch in batch_files:
        rows = read_csv(batch, INPUT_COLUMNS)

        for row in rows:
            processed_count += 1

            row = {
                key: value.strip()
                for key, value in row.items()
            }

            validate_event(row, platforms)

            url = row["source_url"]
            key = event_key(row)

            if url in events_by_url:
                previous = events_by_url[url]

                differences = [
                    field for field in INPUT_COLUMNS
                    if field != "date_collected"
                    and previous[field] != row[field]
                ]

                if differences:
                    raise ValueError(
                        f"Conflicting event observations: {url}; "
                        f"fields: {', '.join(differences)}"
                    )

                duplicate_count += 1
                continue

            if key in signatures:
                raise ValueError(
                    "Potential duplicate event with another URL: "
                    f"{row['event_name']}"
                )

            event = {
                "event_id": f"EVT_{next_id:04d}",
                **row,
            }

            events_by_url[url] = event
            signatures[key] = url

            next_id += 1
            new_count += 1

    events = sorted(
        events_by_url.values(),
        key=lambda row: int(
            row["event_id"].split("_")[1]
        ),
    )

    ids = [
        row["event_id"]
        for row in events
    ]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate event IDs detected.")

    write_csv(
        OUTPUT,
        OUTPUT_COLUMNS,
        events
    )

    platform_counts = dict(
        Counter(
            row["platform"]
            for row in events
        )
    )

    category_counts = dict(
        Counter(
            row["category"]
            for row in events
        )
    )

    year_counts = dict(
        Counter(
            row["event_date"][:4]
            for row in events
        )
    )

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": "PASS",
        "scope": "Local event batch ingestion",
        "collection_method": "Reviewed public event facts",
        "live_source_verification_performed": False,
        "batch_files": [
            path.name for path in batch_files
        ],
        "input_rows_processed": processed_count,
        "previous_event_count": previous_count,
        "new_event_count": new_count,
        "duplicate_rows_skipped": duplicate_count,
        "total_events": len(events),
        "platform_counts": platform_counts,
        "category_counts": category_counts,
        "year_counts": year_counts,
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

    print("Event ingestion: PASSED")
    print(f"Batch files: {len(batch_files)}")
    print(f"New events: {new_count}")
    print(f"Total events: {len(events)}")
    print(f"Platforms: {len(platform_counts)}")
    print(f"Duplicate rows skipped: {duplicate_count}")

    print("\nEvents by platform:")

    for platform, count in sorted(
        platform_counts.items()
    ):
        print(f"  {platform}: {count}")

    print(f"\nDataset: {OUTPUT}")
    print(f"Report: {REPORT}")


if __name__ == "__main__":
    main()
