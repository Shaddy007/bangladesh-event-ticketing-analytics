import csv
import json
from datetime import date, datetime, timezone
from pathlib import Path

from scripts.validation.validate_csv import (
    TIER_TYPES,
    AVAILABILITY,
    is_valid_price,
    parse_iso_date,
)


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
BATCH_DIR = RAW / "price_batches"

OUTPUT = RAW / "ticket_tiers.csv"
EVIDENCE = RAW / "ticket_price_evidence.csv"
REPORT = ROOT / "reports" / "pricing_ingestion_report.json"

BATCH_COLUMNS = [
    "source_url",
    "tier_name",
    "tier_type",
    "price_bdt",
    "sold_out",
    "group_size",
    "date_checked",
    "evidence_locator",
    "notes",
]

TIER_COLUMNS = [
    "tier_id",
    "event_id",
    "tier_name",
    "tier_type",
    "price_bdt",
    "sold_out",
]

EVIDENCE_COLUMNS = [
    "tier_id",
    "event_id",
] + BATCH_COLUMNS


def read_csv(path, columns=None):
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file, strict=True)

        if columns and reader.fieldnames != columns:
            raise ValueError(f"Invalid headers: {path}")

        rows = []

        for row in reader:
            if None in row or any(
                value is None for value in row.values()
            ):
                raise ValueError(
                    f"Malformed CSV row: {path}, "
                    f"line {reader.line_num}"
                )

            rows.append(row)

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


def normalize(value):
    return " ".join(
        value.strip().casefold().split()
    )


def tier_key(event_id, tier_name):
    return event_id, normalize(tier_name)


def validate_price_row(row):
    required = [
        "source_url",
        "tier_name",
        "tier_type",
        "price_bdt",
        "sold_out",
        "date_checked",
        "evidence_locator",
    ]

    for field in required:
        if not row[field].strip():
            raise ValueError(
                f"Missing price field: {field}"
            )

    name = normalize(row["tier_name"])

    if name in {
        "test", "test2", "test ticket",
        "demo", "sample", "placeholder"
    }:
        raise ValueError(
            f"Test ticket detected: {row['tier_name']}"
        )

    if row["tier_type"] not in TIER_TYPES:
        raise ValueError("Invalid ticket tier type.")

    if row["sold_out"] not in AVAILABILITY:
        raise ValueError("Invalid availability status.")

    if not is_valid_price(row["price_bdt"]):
        raise ValueError("Invalid BDT price.")

    if row["group_size"]:
        if (
            not row["group_size"].isascii()
            or not row["group_size"].isdigit()
            or int(row["group_size"]) < 1
        ):
            raise ValueError("Invalid group size.")

    checked = parse_iso_date(
        row["date_checked"]
    )

    if checked is None or not (
        date(2023, 1, 1) <= checked <= date.today()
    ):
        raise ValueError("Invalid verification date.")


def main():
    events = read_csv(RAW / "events.csv")

    if not events:
        raise ValueError("Event dataset is empty.")

    event_lookup = {
        row["source_url"]: row
        for row in events
    }

    event_ids = {
        row["event_id"]
        for row in events
    }

    if len(event_lookup) != len(events):
        raise ValueError("Duplicate event source URLs.")

    if len(event_ids) != len(events):
        raise ValueError("Duplicate event IDs.")

    batch_files = sorted(
        BATCH_DIR.glob("price_batch_*.csv")
    )

    if not batch_files:
        raise FileNotFoundError("No price batches found.")

    existing = {}
    existing_ids = set()
    next_id = 1

    if OUTPUT.exists():
        for row in read_csv(OUTPUT, TIER_COLUMNS):
            key = tier_key(
                row["event_id"],
                row["tier_name"]
            )

            tier_id = row["tier_id"]
            suffix = tier_id.removeprefix("TIER_")

            if (
                not tier_id.startswith("TIER_")
                or not suffix.isascii()
                or not suffix.isdigit()
                or len(suffix) < 4
                or int(suffix) < 1
            ):
                raise ValueError("Invalid existing tier ID.")

            if key in existing or tier_id in existing_ids:
                raise ValueError("Duplicate existing tier.")

            if row["event_id"] not in event_ids:
                raise ValueError("Existing orphan ticket tier.")

            existing[key] = row
            existing_ids.add(tier_id)

            next_id = max(
                next_id, int(suffix) + 1
            )

    tiers = {}
    evidence = {}
    input_count = 0

    for batch in batch_files:
        for raw in read_csv(batch, BATCH_COLUMNS):
            input_count += 1

            row = {
                key: value.strip()
                for key, value in raw.items()
            }

            validate_price_row(row)

            event = event_lookup.get(
                row["source_url"]
            )

            if event is None:
                raise ValueError(
                    "Price references an unmatched event URL: "
                    f"{row['source_url']}"
                )

            event_id = event["event_id"]

            key = tier_key(
                event_id,
                row["tier_name"]
            )

            if key in tiers:
                previous = {
                    field: evidence[key][field]
                    for field in BATCH_COLUMNS
                }

                if previous != row:
                    raise ValueError(
                        f"Conflicting price observations: {key}"
                    )

                continue

            previous = existing.get(key)

            if previous:
                tier_id = previous["tier_id"]
            else:
                tier_id = f"TIER_{next_id:04d}"
                next_id += 1

            tier = {
                "tier_id": tier_id,
                "event_id": event_id,
                "tier_name": row["tier_name"],
                "tier_type": row["tier_type"],
                "price_bdt": row["price_bdt"],
                "sold_out": row["sold_out"],
            }

            if previous and previous != tier:
                raise ValueError(
                    f"Existing tier differs from source batch: {key}"
                )

            tiers[key] = tier

            evidence[key] = {
                "tier_id": tier_id,
                "event_id": event_id,
                **row,
            }

    missing_existing = set(existing) - set(tiers)

    if missing_existing:
        raise ValueError(
            "Previously collected tiers are missing from batches. "
            "Review source files before continuing."
        )

    tier_rows = sorted(
        tiers.values(),
        key=lambda row: int(
            row["tier_id"].split("_")[1]
        ),
    )

    evidence_rows = sorted(
        evidence.values(),
        key=lambda row: int(
            row["tier_id"].split("_")[1]
        ),
    )

    if not tier_rows:
        raise ValueError("No valid price observations.")

    priced_event_ids = {
        row["event_id"]
        for row in tier_rows
    }

    coverage = (
        len(priced_event_ids) / len(events) * 100
    )

    platforms = sorted({
        row["platform"]
        for row in events
    })

    platform_coverage = {}

    for platform in platforms:
        platform_event_ids = {
            row["event_id"]
            for row in events
            if row["platform"] == platform
        }

        priced_count = len(
            platform_event_ids & priced_event_ids
        )

        platform_coverage[platform] = {
            "events": len(platform_event_ids),
            "events_with_prices": priced_count,
            "coverage_pct": round(
                priced_count
                / len(platform_event_ids) * 100,
                2
            ),
            "ticket_tiers": sum(
                row["event_id"] in platform_event_ids
                for row in tier_rows
            ),
        }

    write_csv(
        OUTPUT, TIER_COLUMNS, tier_rows
    )

    write_csv(
        EVIDENCE, EVIDENCE_COLUMNS, evidence_rows
    )

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": "PASS",
        "scope": "Local ticket-tier ingestion",
        "live_source_verification_performed": False,
        "batch_files": [
            path.name for path in batch_files
        ],
        "input_price_observations": input_count,
        "total_ticket_tiers": len(tier_rows),
        "total_events": len(events),
        "events_with_prices": len(priced_event_ids),
        "events_without_prices": (
            len(events) - len(priced_event_ids)
        ),
        "pricing_coverage_pct": round(coverage, 2),
        "platform_coverage": platform_coverage,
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

    print("Ticket-tier ingestion: PASSED")
    print(f"Events: {len(events)}")
    print(f"Ticket tiers: {len(tier_rows)}")
    print(f"Events with prices: {len(priced_event_ids)}")
    print(f"Pricing coverage: {coverage:.2f}%")
    print(f"Price evidence records: {len(evidence_rows)}")


if __name__ == "__main__":
    main()
