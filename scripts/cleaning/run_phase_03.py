import csv
import getpass
import hashlib
import json
import os
import re
import subprocess
import sys

from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
from psycopg import sql


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
CLEANED = INTERIM / "cleaned"
TRANSFORMED = INTERIM / "transformed"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

DB_NAME = os.getenv(
    "TICKETING_DB",
    "bangladesh_event_ticketing"
)

TABLE_COLUMNS = {
    "sources": [
        "source_id", "source_url", "source_type",
        "publisher", "published_date", "accessed_at",
        "access_date", "retrieval_status",
        "verification_status", "snapshot_path",
        "content_hash", "notes"
    ],
    "platforms": [
        "platform_id", "platform_name",
        "official_url", "source_id", "date_verified"
    ],
    "events": [
        "event_id", "platform_id", "event_group_id",
        "event_name", "category", "city", "venue",
        "event_date", "event_status",
        "date_collected", "source_id"
    ],
    "ticket_tiers": [
        "tier_id", "event_id", "tier_name", "tier_type",
        "price_bdt", "price_basis", "service_fee_bdt",
        "group_size", "sold_out", "date_collected",
        "source_id"
    ],
    "incidents": [
        "incident_id", "incident_date", "reported_on",
        "platform_id", "event_name", "issue_type",
        "description", "severity",
        "verification_status", "source_id"
    ],
    "platform_features": [
        "platform_id", "feature", "available",
        "applicability", "source_id",
        "date_checked", "notes"
    ],
    "reviews": [
        "review_id", "platform_id", "app_package_id",
        "review_date", "review_text", "rating",
        "language", "relevance_status",
        "date_collected", "source_id"
    ],
    "themes": [
        "theme_id", "theme_name", "description"
    ],
    "review_themes": [
        "review_id", "theme_id",
        "classification_method", "validation_status"
    ],
    "evidence": [
        "dataset_name", "record_id", "field_name",
        "source_id", "evidence_locator",
        "observed_value", "verification_status",
        "checked_at", "checked_date", "notes"
    ]
}

LOAD_ORDER = list(TABLE_COLUMNS)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file, strict=True)

        require(
            reader.fieldnames is not None,
            f"Missing CSV headers: {path}"
        )

        rows = list(reader)

        for row in rows:
            require(
                None not in row
                and all(v is not None for v in row.values()),
                f"Malformed CSV row: {path}"
            )

        return rows


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary = path.with_suffix(".csv.tmp")

    with temporary.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            lineterminator="\n"
        )

        writer.writeheader()
        writer.writerows(rows)

    temporary.replace(path)


def project(row, columns):
    return {
        column: row.get(column, "")
        for column in columns
    }


def unique_index(rows, key):
    result = {}

    for row in rows:
        value = row[key]

        require(
            bool(value),
            f"Blank key: {key}"
        )

        require(
            value not in result,
            f"Duplicate key: {key}={value}"
        )

        result[value] = row

    return result


def raw_fingerprints():
    return {
        path.relative_to(ROOT).as_posix():
        hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(RAW.rglob("*.csv"))
    }


def domain(url):
    return (urlsplit(url).hostname or "").removeprefix(
        "www."
    )


def validate_url(url):
    parsed = urlsplit(url)

    require(
        parsed.scheme in {"https", "http"}
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
        and not any(c.isspace() for c in url),
        f"Invalid URL: {url}"
    )


def run_existing_pipelines():
    for filename in [
        "clean_datasets.py",
        "transform_events.py"
    ]:
        path = ROOT / "scripts" / "cleaning" / filename

        subprocess.run(
            [sys.executable, str(path)],
            cwd=ROOT,
            check=True
        )


class SourceRegistry:

    def __init__(self):
        self.sources = {}
        self.used_ids = {}
        self.previous_ids = {}

        path = PROCESSED / "sources.csv"

        if path.exists():
            for row in read_csv(path):
                self.previous_ids[
                    row["source_url"]
                ] = row["source_id"]

        self.next_id = max(
            [
                int(value.split("_")[1])
                for value in self.previous_ids.values()
                if re.fullmatch(r"SRC_\d+", value)
            ] + [5]
        ) + 1

    def register(
        self,
        url,
        source_type,
        publisher,
        observed_date,
        preferred_id=None,
        published_date="",
        reviewed=False
    ):
        validate_url(url)

        require(
            bool(observed_date),
            f"Missing observation date: {url}"
        )

        if url in self.sources:
            row = self.sources[url]

            if preferred_id:
                require(
                    row["source_id"] == preferred_id,
                    f"Conflicting source ID: {url}"
                )

            if published_date:
                require(
                    row["published_date"] in {
                        "", published_date
                    },
                    f"Conflicting publication date: {url}"
                )

                row["published_date"] = published_date

            row["access_date"] = max(
                row["access_date"],
                observed_date
            )

            return row["source_id"]

        previous_id = self.previous_ids.get(url)

        if preferred_id and previous_id:
            require(
                preferred_id == previous_id,
                f"Previous source ID differs: {url}"
            )

        source_id = preferred_id or previous_id

        if not source_id:
            while (
                f"SRC_{self.next_id:04d}" in self.used_ids
                or f"SRC_{self.next_id:04d}"
                in self.previous_ids.values()
            ):
                self.next_id += 1

            source_id = f"SRC_{self.next_id:04d}"
            self.next_id += 1

        require(
            source_id not in self.used_ids,
            f"Duplicate source ID: {source_id}"
        )

        self.used_ids[source_id] = url

        self.sources[url] = {
            "source_id": source_id,
            "source_url": url,
            "source_type": source_type,
            "publisher": publisher or domain(url),
            "published_date": published_date,
            "accessed_at": "",
            "access_date": observed_date,
            "retrieval_status": (
                "Accessible" if reviewed else ""
            ),
            "verification_status": (
                "Verified" if reviewed else "Pending"
            ),
            "snapshot_path": "",
            "content_hash": "",
            "notes": (
                "Original platform discovery evidence. "
                if reviewed else
                "Previously collected source; "
                "full factual re-verification pending. "
            ) + (
                "Exact retrieval timestamp and "
                "local content snapshot unavailable."
            )
        }

        return source_id


def extract_fee(notes):
    match = re.search(
        r"\bseparate BDT\s+([\d,]+(?:\.\d+)?)"
        r"\s+(?:service|platform)\s+fee\b",
        notes,
        flags=re.IGNORECASE
    )

    if not match:
        return ""

    fee = Decimal(
        match.group(1).replace(",", "")
    )

    require(fee >= 0, "Negative service fee.")

    return format(fee, "f")


def price_source(row):
    match = re.search(
        r"pricing evidence URL (https?://\S+)",
        row["notes"]
    )

    if match:
        return match.group(1)

    return row["source_url"]


def offering_kind(row):
    text = (
        row["tier_name"] + " " + row["notes"]
    ).casefold()

    group_size = row["group_size"]

    if any(
        term in text
        for term in ["per canvas", "workshop"]
    ):
        return "Workshop or Activity"

    if any(
        term in text
        for term in [
            "competition registration",
            "per participant",
            "registration fee"
        ]
    ):
        return "Competition or Registration"

    if (
        row["tier_type"] == "Group"
        or (
            group_size
            and int(group_size) > 1
        )
    ):
        return "Group or Promotional Bundle"

    if any(
        term in text
        for term in [
            "breakfast", "food", "drink",
            "combo", "heritage tour",
            "combined admission", "two day",
            "three-day", "all access"
        ]
    ):
        return "Admission Bundle"

    if group_size == "1":
        return "Individual Admission"

    return "Admission Scope Unconfirmed"


def prepare_data():
    before = raw_fingerprints()

    run_existing_pipelines()

    registry = SourceRegistry()
    tables = {
        table: [] for table in LOAD_ORDER
    }

    evidence = []
    evidence_keys = set()

    def add_evidence(
        dataset,
        record_id,
        values,
        source_id,
        checked_date,
        locator,
        notes="",
        status="Pending"
    ):
        for field, value in values.items():
            if value is None or value == "":
                continue

            key = (
                dataset,
                record_id,
                field,
                source_id,
                str(value)
            )

            if key in evidence_keys:
                continue

            evidence_keys.add(key)

            evidence.append({
                "dataset_name": dataset,
                "record_id": record_id,
                "field_name": field,
                "source_id": source_id,
                "evidence_locator": locator,
                "observed_value": str(value),
                "verification_status": (
                    "Inconclusive"
                    if value == "Unknown"
                    else status
                ),
                "checked_at": "",
                "checked_date": checked_date,
                "notes": notes
            })

    # --------------------------------------------------
    # 1. Platforms
    # --------------------------------------------------

    platforms = read_csv(
        CLEANED / "platforms.csv"
    )

    discovery = unique_index(
        read_csv(
            CLEANED / "platform_source_discovery.csv"
        ),
        "source_id"
    )

    platform_lookup = {
        row["platform_name"]: row["platform_id"]
        for row in platforms
    }

    require(
        len(platform_lookup) == len(platforms),
        "Duplicate platform names."
    )

    for row in platforms:
        source = discovery[row["source_id"]]

        require(
            source["platform_id"] == row["platform_id"],
            "Platform-source relationship mismatch."
        )

        sid = registry.register(
            source["source_url"],
            source["source_type"],
            row["platform_name"],
            row["date_verified"],
            preferred_id=row["source_id"],
            reviewed=(
                source["verification_status"] == "Verified"
            )
        )

        tables["platforms"].append(
            project(row, TABLE_COLUMNS["platforms"])
        )

        add_evidence(
            "platforms",
            row["platform_id"],
            {
                "platform_name": row["platform_name"],
                "official_url": row["official_url"]
            },
            sid,
            row["date_verified"],
            "Official platform information",
            source["evidence_summary"],
            status=(
                "Verified"
                if source["verification_status"] == "Verified"
                else "Pending"
            )
        )

    # --------------------------------------------------
    # 2. Events
    # --------------------------------------------------

    events = read_csv(
        TRANSFORMED / "events.csv"
    )

    event_lookup = unique_index(
        events,
        "event_id"
    )

    event_context = []

    for row in events:
        require(
            platform_lookup[row["platform"]]
            == row["platform_id"],
            "Incorrect event platform mapping."
        )

        sid = registry.register(
            row["source_url"],
            "Event Listing",
            row["platform"],
            row["date_collected"]
        )

        output = project(
            {**row, "source_id": sid},
            TABLE_COLUMNS["events"]
        )

        tables["events"].append(output)

        add_evidence(
            "events",
            row["event_id"],
            project(
                row,
                [
                    "event_name",
                    "event_date",
                    "city",
                    "venue",
                    "platform_id"
                ]
            ),
            sid,
            row["date_collected"],
            "Published event listing",
            "Listing evidence does not prove event occurrence."
        )

        add_evidence(
            "events",
            row["event_id"],
            {"category": row["category"]},
            sid,
            row["date_collected"],
            "Event classification",
            "Analyst-defined category."
        )

        if row["event_status_source_url"]:
            status_sid = registry.register(
                row["event_status_source_url"],
                "News Article",
                "",
                row["date_collected"]
            )

            add_evidence(
                "events",
                row["event_id"],
                {"event_status": row["event_status"]},
                status_sid,
                row["date_collected"],
                "Event outcome report",
                "Previously reviewed cancellation evidence."
            )

        event_context.append({
            "event_id": row["event_id"],
            "platform": row["platform"],
            "event_year": row["event_year"],
            "event_month": row["event_month"],
            "event_quarter": row["event_quarter"],
            "original_city": row["original_city"],
            "date_position_at_collection":
                row["date_position_at_collection"],
            "date_review_required":
                row["date_review_required"],
            "venue_review_required":
                row["venue_review_required"],
            "platform_review_required":
                row["platform_review_required"],
            "duplicate_review_required":
                row["duplicate_review_required"],
            "review_required": row["review_required"],
            "event_status_source_url":
                row["event_status_source_url"],
            "source_url": row["source_url"]
        })

    # --------------------------------------------------
    # 3. Ticket Prices
    # --------------------------------------------------

    tiers = read_csv(
        CLEANED / "ticket_tiers.csv"
    )

    price_evidence = unique_index(
        read_csv(
            CLEANED / "ticket_price_evidence.csv"
        ),
        "tier_id"
    )

    pricing_context = []

    for row in tiers:
        details = price_evidence[row["tier_id"]]
        event = event_lookup[row["event_id"]]

        require(
            details["source_url"] == event["source_url"],
            "Price-to-event evidence mismatch."
        )

        require(
            all(
                row[column] == details[column]
                for column in row
            ),
            "Ticket price differs from evidence."
        )

        require(
            bool(re.fullmatch(
                r"[0-9]+",
                row["price_bdt"]
            )),
            "Invalid BDT price."
        )

        price = Decimal(row["price_bdt"])
        fee = extract_fee(details["notes"])
        group_size = details["group_size"]

        if group_size:
            require(
                group_size.isdigit()
                and int(group_size) >= 1,
                "Invalid ticket group size."
            )

        basis = "Base" if fee != "" else "Unknown"

        actual_source = price_source(details)

        sid = registry.register(
            actual_source,
            "Event Listing",
            event["platform"],
            details["date_checked"]
        )

        output = {
            **row,
            "price_basis": basis,
            "service_fee_bdt": fee,
            "group_size": group_size,
            "date_collected": details["date_checked"],
            "source_id": sid
        }

        tables["ticket_tiers"].append(
            project(
                output,
                TABLE_COLUMNS["ticket_tiers"]
            )
        )

        add_evidence(
            "ticket_tiers",
            row["tier_id"],
            {
                "tier_name": row["tier_name"],
                "price_bdt": row["price_bdt"],
                "price_basis": basis,
                "service_fee_bdt": fee,
                "group_size": group_size,
                "sold_out": row["sold_out"]
            },
            sid,
            details["date_checked"],
            details["evidence_locator"],
            details["notes"]
        )

        add_evidence(
            "ticket_tiers",
            row["tier_id"],
            {"tier_type": row["tier_type"]},
            sid,
            details["date_checked"],
            "Ticket classification",
            "Analyst-defined tier classification."
        )

        kind = offering_kind({
            **row,
            **details
        })

        total = (
            format(price + Decimal(fee), ".2f")
            if fee != ""
            else ""
        )

        per_person = (
            format(
                price / Decimal(group_size),
                ".2f"
            )
            if group_size
            and kind in {
                "Individual Admission",
                "Group or Promotional Bundle"
            }
            else ""
        )

        fee_pct = (
            format(
                Decimal(fee) / price * 100,
                ".2f"
            )
            if fee != "" and price > 0
            else ""
        )

        pricing_context.append({
            "tier_id": row["tier_id"],
            "event_id": row["event_id"],
            "offering_kind": kind,
            "individual_comparison_candidate": (
                "Y"
                if kind == "Individual Admission"
                else "N"
            ),
            "listed_price_bdt": row["price_bdt"],
            "service_fee_bdt": fee,
            "listed_price_plus_documented_fee_bdt": total,
            "listed_price_per_person_bdt": per_person,
            "service_fee_pct": fee_pct,
            "group_size": group_size,
            "price_basis": basis,
            "event_status": event["event_status"],
            "event_review_required": event["review_required"],
            "source_url": actual_source,
            "notes": details["notes"]
        })

    # --------------------------------------------------
    # 4. Incidents
    # --------------------------------------------------

    incidents = read_csv(
        CLEANED / "incidents.csv"
    )

    incident_lookup = unique_index(
        incidents,
        "incident_id"
    )

    incident_evidence = unique_index(
        read_csv(
            CLEANED / "incident_evidence.csv"
        ),
        "incident_id"
    )

    incident_context = []

    for row in incidents:
        extra = incident_evidence[row["incident_id"]]

        require(
            row["source_url"] == extra["source_url"],
            "Incident source mismatch."
        )

        sid = registry.register(
            row["source_url"],
            "News Article",
            row["source_name"],
            extra["date_checked"],
            published_date=extra["reported_on"]
        )

        pid = platform_lookup.get(
            row["platform"], ""
        )

        output = {
            **row,
            "platform_id": pid,
            "reported_on": extra["reported_on"],
            "verification_status":
                extra["verification_status"],
            "source_id": sid
        }

        tables["incidents"].append(
            project(
                output,
                TABLE_COLUMNS["incidents"]
            )
        )

        add_evidence(
            "incidents",
            row["incident_id"],
            {
                "incident_date": row["incident_date"],
                "reported_on": extra["reported_on"],
                "event_name": row["event_name"],
                "description": row["description"],
                "platform_id": pid,
                "verification_status":
                    extra["verification_status"]
            },
            sid,
            extra["date_checked"],
            "Primary news report",
            "Platform association does not establish liability."
        )

        add_evidence(
            "incidents",
            row["incident_id"],
            {
                "issue_type": row["issue_type"],
                "severity": row["severity"]
            },
            sid,
            extra["date_checked"],
            "Incident classification",
            "Analyst-defined classification."
        )

        if row["incident_id"] == "INC014":
            role = (
                "Official ticketing partner; "
                "allegations concern third-party activity"
            )
        elif row["platform"] == "Unknown":
            role = "Platform association not established"
        else:
            role = (
                "Named in research; responsibility "
                "must not be inferred"
            )

        incident_context.append({
            "incident_id": row["incident_id"],
            "reported_platform": row["platform"],
            "registered_platform_id": pid,
            "platform_role": role,
            "reported_on": extra["reported_on"],
            "incident_date": row["incident_date"],
            "verification_status":
                extra["verification_status"],
            "source_url": row["source_url"]
        })

    # Supplementary incident evidence

    for path in sorted(
        RAW.glob("incident_supplementary_sources*.csv")
    ):
        for row in read_csv(path):
            require(
                row["incident_id"] in incident_lookup,
                "Orphan supplementary incident source."
            )

            sid = registry.register(
                row["source_url"],
                "News Article",
                row["source_name"],
                row["date_checked"]
            )

            add_evidence(
                "incidents",
                row["incident_id"],
                {
                    "description": row["evidence_summary"]
                },
                sid,
                row["date_checked"],
                "Supplementary supporting evidence",
                "Supports selected context, not necessarily "
                "the entire primary incident description."
            )

    # --------------------------------------------------
    # 5. Platform Features
    # --------------------------------------------------

    features = read_csv(
        CLEANED / "platform_feature_evidence.csv"
    )

    feature_keys = set()

    for row in features:
        pid = platform_lookup[row["platform"]]

        key = (pid, row["feature"])

        require(
            key not in feature_keys,
            "Duplicate platform-feature combination."
        )

        feature_keys.add(key)

        require(
            row["available"] in {
                "Y", "N", "Unknown"
            },
            "Invalid feature availability."
        )

        require(
            row["applicability"] in {
                "Platform-wide", "Conditional", "Unknown"
            },
            "Invalid feature applicability."
        )

        source_type = (
            "App Store"
            if domain(row["evidence_url"])
            == "play.google.com"
            else "Platform Documentation"
        )

        sid = registry.register(
            row["evidence_url"],
            source_type,
            row["platform"],
            row["date_checked"]
        )

        output = {
            **row,
            "platform_id": pid,
            "source_id": sid
        }

        tables["platform_features"].append(
            project(
                output,
                TABLE_COLUMNS["platform_features"]
            )
        )

        add_evidence(
            "platform_features",
            pid + "::" + row["feature"],
            {
                "available": row["available"],
                "applicability": row["applicability"]
            },
            sid,
            row["date_checked"],
            row["feature"],
            row["notes"]
        )

    require(
        len(feature_keys) == len(platforms) * 12,
        "Incomplete platform feature matrix."
    )

    feature_sets = {
        pid: {
            feature
            for platform_id, feature in feature_keys
            if platform_id == pid
        }
        for pid in platform_lookup.values()
    }

    require(
        all(
            len(items) == 12
            for items in feature_sets.values()
        ),
        "Incorrect feature count per platform."
    )

    require(
        len({
            frozenset(items)
            for items in feature_sets.values()
        }) == 1,
        "Platforms have different feature definitions."
    )

    # --------------------------------------------------
    # 6. Customer Review Feasibility
    # --------------------------------------------------

    reviews = read_csv(
        CLEANED / "reviews.csv"
    )

    require(
        not reviews,
        "New reviews require privacy and relevance "
        "validation before loading."
    )

    apps = read_csv(
        CLEANED / "app_registry.csv"
    )

    review_status = read_csv(
        CLEANED / "review_collection_status.csv"
    )

    require(
        {
            row["platform_id"] for row in apps
        } == set(platform_lookup.values()),
        "Application registry mismatch."
    )

    for row in apps:
        if row["store_url"]:
            registry.register(
                row["store_url"],
                "App Store",
                row["publisher"],
                row["date_checked"]
            )

        if row["official_evidence_url"]:
            registry.register(
                row["official_evidence_url"],
                "Platform Documentation",
                row["platform"],
                row["date_checked"]
            )

    for row in review_status:
        registry.register(
            row["source_url"],
            (
                "App Store"
                if domain(row["source_url"])
                == "play.google.com"
                else "Platform Documentation"
            ),
            row["platform"],
            row["date_checked"]
        )

    # No synthetic reviews, themes or review classifications.

    # --------------------------------------------------
    # 7. Targeted Audit Evidence
    # --------------------------------------------------

    audit_decisions = read_csv(
        CLEANED / "source_audit_decisions.csv"
    )

    audit_context = []

    for row in audit_decisions:
        url = row["evidence_url"]

        source_type = (
            "News Article"
            if row["dataset"] == "incidents"
            or row["field_name"] == "event_status"
            else "Event Listing"
        )

        sid = registry.register(
            url,
            source_type,
            "",
            row["date_checked"]
        )

        audit_context.append({
            **row,
            "source_id": sid
        })

    tables["sources"] = sorted(
        registry.sources.values(),
        key=lambda row: int(
            row["source_id"].split("_")[1]
        )
    )

    tables["evidence"] = evidence

    # --------------------------------------------------
    # 8. Reconciliation Before Export
    # --------------------------------------------------

    raw_counts = {
        "platforms": len(platforms),
        "events": len(events),
        "ticket_tiers": len(tiers),
        "incidents": len(incidents),
        "platform_features": len(features),
        "reviews": len(reviews)
    }

    for table, count in raw_counts.items():
        require(
            len(tables[table]) == count,
            f"Record count changed: {table}"
        )

    source_ids = {
        row["source_id"]
        for row in tables["sources"]
    }

    for table in LOAD_ORDER:
        for row in tables[table]:
            if "source_id" in row:
                require(
                    row["source_id"] in source_ids,
                    f"Orphan source reference: {table}"
                )

    require(
        before == raw_fingerprints(),
        "Raw data changed during ETL."
    )

    PROCESSED.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORTS.mkdir(
        parents=True,
        exist_ok=True
    )

    for table, columns in TABLE_COLUMNS.items():
        write_csv(
            PROCESSED / f"{table}.csv",
            columns,
            tables[table]
        )

    sidecars = {
        "event_analysis_context.csv": event_context,
        "ticket_price_analysis_context.csv": pricing_context,
        "incident_platform_context.csv": incident_context,
        "source_audit_context.csv": audit_context,
        "app_registry.csv": apps,
        "review_collection_status.csv": review_status
    }

    for filename, rows in sidecars.items():
        require(
            bool(rows),
            f"Expected context file is empty: {filename}"
        )

        write_csv(
            PROCESSED / filename,
            list(rows[0]),
            rows
        )

    priced_events = {
        row["event_id"] for row in tiers
    }

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "etl_status": "PASS",
        "raw_data_unchanged": True,
        "records_removed": 0,
        "database_ready_table_counts": {
            table: len(rows)
            for table, rows in tables.items()
        },
        "events_with_prices": len(priced_events),
        "pricing_coverage_pct": round(
            100 * len(priced_events) / len(events),
            2
        ),
        "documented_service_fee_records": sum(
            row["service_fee_bdt"] != ""
            for row in pricing_context
        ),
        "individual_comparison_candidates": sum(
            row["individual_comparison_candidate"] == "Y"
            for row in pricing_context
        ),
        "offering_kind_counts": dict(
            Counter(
                row["offering_kind"]
                for row in pricing_context
            )
        ),
        "feature_status_counts": dict(
            Counter(
                row["available"]
                for row in features
            )
        ),
        "unmapped_incident_platforms": sum(
            not row["registered_platform_id"]
            for row in incident_context
        ),
        "source_verification_complete": False,
        "review_analysis_available": False,
        "database_reconciled": False
    }

    save_report(report)

    print("\nETL preparation: PASSED")

    for table, rows in tables.items():
        print(f"{table}: {len(rows)}")

    print("Raw data unchanged: True")

    return report


def save_report(report):
    path = REPORTS / "phase_03_etl_report.json"

    path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


# ------------------------------------------------------
# 9. PostgreSQL Database and Schema
# ------------------------------------------------------

def connection_parameters(password, database):
    return {
        "host": "localhost",
        "port": 5432,
        "dbname": database,
        "user": "postgres",
        "password": password
    }


def create_database(password):
    require(
        DB_NAME not in {
            "postgres",
            "template0",
            "template1"
        },
        "Refusing to use a PostgreSQL system database."
    )

    with psycopg.connect(
        **connection_parameters(
            password,
            "postgres"
        ),
        autocommit=True
    ) as connection:

        exists = connection.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM pg_database
                WHERE datname = %s
            )
            """,
            (DB_NAME,)
        ).fetchone()[0]

        if not exists:
            connection.execute(
                sql.SQL(
                    "CREATE DATABASE {}"
                ).format(
                    sql.Identifier(DB_NAME)
                )
            )

            print(f"Database created: {DB_NAME}")
        else:
            print(f"Database exists: {DB_NAME}")


def deploy_schema(connection):
    existing = connection.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'ticketing'
          AND table_type = 'BASE TABLE'
        """
    ).fetchall()

    existing_tables = {
        row[0] for row in existing
    }

    expected_tables = set(TABLE_COLUMNS)

    if not existing_tables:
        ddl = (
            ROOT / "sql" / "02_create_tables.sql"
        ).read_text(
            encoding="utf-8-sig"
        )

        require(
            not re.search(
                r"^\s*(BEGIN|COMMIT|ROLLBACK)\s*;",
                ddl,
                flags=re.IGNORECASE | re.MULTILINE
            ),
            "Schema script contains transaction control. "
            "Review before automated deployment."
        )

        connection.execute(ddl)

    else:
        require(
            existing_tables == expected_tables,
            "Existing ticketing schema differs from "
            "the expected ten-table schema."
        )

    # Preserve date-only source provenance.
    # Do not fabricate exact timestamps.

    migrations = [
        """
        ALTER TABLE ticketing.sources
        ADD COLUMN IF NOT EXISTS access_date DATE
        """,
        """
        ALTER TABLE ticketing.sources
        ALTER COLUMN accessed_at DROP NOT NULL
        """,
        """
        ALTER TABLE ticketing.sources
        ALTER COLUMN retrieval_status DROP NOT NULL
        """,
        """
        ALTER TABLE ticketing.evidence
        ADD COLUMN IF NOT EXISTS checked_date DATE
        """,
        """
        ALTER TABLE ticketing.evidence
        ALTER COLUMN checked_at DROP NOT NULL
        """
    ]

    for statement in migrations:
        connection.execute(statement)

    for table, columns in TABLE_COLUMNS.items():
        actual = connection.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'ticketing'
              AND table_name = %s
            """,
            (table,)
        ).fetchall()

        actual_columns = {
            row[0] for row in actual
        }

        missing = set(columns) - actual_columns

        require(
            not missing,
            f"Missing database columns in {table}: {missing}"
        )

    print("PostgreSQL schema validation: PASSED")


# ------------------------------------------------------
# 10. Safe Loading and Exact Reconciliation
# ------------------------------------------------------

def identical_rows(
    connection,
    target,
    stage,
    columns
):
    query = sql.SQL("""
        SELECT
            NOT EXISTS (
                SELECT {cols} FROM {target}
                EXCEPT ALL
                SELECT {cols} FROM {stage}
            )
            AND NOT EXISTS (
                SELECT {cols} FROM {stage}
                EXCEPT ALL
                SELECT {cols} FROM {target}
            )
    """).format(
        cols=columns,
        target=target,
        stage=stage
    )

    return connection.execute(
        query
    ).fetchone()[0]


def load_table(connection, table):
    columns = TABLE_COLUMNS[table]

    target = sql.Identifier(
        "ticketing",
        table
    )

    stage = sql.Identifier(
        f"stage_{table}"
    )

    column_sql = sql.SQL(", ").join(
        sql.Identifier(column)
        for column in columns
    )

    connection.execute(
        sql.SQL("""
            CREATE TEMP TABLE {stage}
            ON COMMIT DROP AS
            SELECT {columns}
            FROM {target}
            WITH NO DATA
        """).format(
            stage=stage,
            columns=column_sql,
            target=target
        )
    )

    copy_query = sql.SQL("""
        COPY {stage} ({columns})
        FROM STDIN
        WITH (FORMAT CSV, HEADER TRUE)
    """).format(
        stage=stage,
        columns=column_sql
    )

    path = PROCESSED / f"{table}.csv"

    with connection.cursor() as cursor:
        with cursor.copy(copy_query) as copy:
            with path.open("rb") as file:
                while chunk := file.read(65536):
                    copy.write(chunk)

    incoming_count = connection.execute(
        sql.SQL(
            "SELECT COUNT(*) FROM {}"
        ).format(stage)
    ).fetchone()[0]

    existing_count = connection.execute(
        sql.SQL(
            "SELECT COUNT(*) FROM {}"
        ).format(target)
    ).fetchone()[0]

    if existing_count == 0:
        connection.execute(
            sql.SQL("""
                INSERT INTO {target} ({columns})
                SELECT {columns}
                FROM {stage}
            """).format(
                target=target,
                columns=column_sql,
                stage=stage
            )
        )

    else:
        require(
            identical_rows(
                connection,
                target,
                stage,
                column_sql
            ),
            f"Existing database records differ in {table}. "
            "No overwrite or deletion performed."
        )

    actual_count = connection.execute(
        sql.SQL(
            "SELECT COUNT(*) FROM {}"
        ).format(target)
    ).fetchone()[0]

    require(
        actual_count == incoming_count,
        f"Database row count mismatch: {table}"
    )

    require(
        identical_rows(
            connection,
            target,
            stage,
            column_sql
        ),
        f"Database content mismatch: {table}"
    )

    print(f"{table}: {actual_count} rows reconciled")

    return actual_count


def load_database(report):
    password = getpass.getpass(
        "\nPostgreSQL password for postgres: "
    )

    create_database(password)

    counts = {}

    with psycopg.connect(
        **connection_parameters(
            password,
            DB_NAME
        )
    ) as connection:

        deploy_schema(connection)

        for table in LOAD_ORDER:
            counts[table] = load_table(
                connection,
                table
            )

        checks = {
            "orphan_ticket_tiers": """
                SELECT COUNT(*)
                FROM ticketing.ticket_tiers t
                LEFT JOIN ticketing.events e
                    ON t.event_id = e.event_id
                WHERE e.event_id IS NULL
            """,
            "orphan_event_platforms": """
                SELECT COUNT(*)
                FROM ticketing.events e
                LEFT JOIN ticketing.platforms p
                    ON e.platform_id = p.platform_id
                WHERE p.platform_id IS NULL
            """,
            "orphan_evidence_sources": """
                SELECT COUNT(*)
                FROM ticketing.evidence e
                LEFT JOIN ticketing.sources s
                    ON e.source_id = s.source_id
                WHERE s.source_id IS NULL
            """,
            "invalid_prices": """
                SELECT COUNT(*)
                FROM ticketing.ticket_tiers
                WHERE price_bdt < 0
            """,
            "sources_without_observation_date": """
                SELECT COUNT(*)
                FROM ticketing.sources
                WHERE accessed_at IS NULL
                  AND access_date IS NULL
            """,
            "evidence_without_observation_date": """
                SELECT COUNT(*)
                FROM ticketing.evidence
                WHERE checked_at IS NULL
                  AND checked_date IS NULL
            """
        }

        check_results = {}

        for name, query in checks.items():
            count = connection.execute(
                query
            ).fetchone()[0]

            check_results[name] = count

            require(
                count == 0,
                f"Database integrity check failed: {name}"
            )

        require(
            counts == report[
                "database_ready_table_counts"
            ],
            "CSV-to-database count mismatch."
        )

    # Connection context commits only after
    # all loading and reconciliation checks pass.

    report["database_name"] = DB_NAME
    report["database_schema"] = "ticketing"
    report["database_table_counts"] = counts
    report["database_integrity_checks"] = check_results
    report["database_reconciled"] = True
    report["database_load_status"] = "PASS"

    save_report(report)

    print("\nDatabase loading: PASSED")
    print("Database integrity: PASSED")
    print("CSV-to-database reconciliation: PASSED")
    print("Phase 03 execution: PASSED")


def main():
    require(
        len(sys.argv) == 2
        and sys.argv[1] in {
            "--prepare", "--all"
        },
        "Usage: run_phase_03.py --prepare | --all"
    )

    report = prepare_data()

    if sys.argv[1] == "--all":
        load_database(report)


if __name__ == "__main__":
    main()
