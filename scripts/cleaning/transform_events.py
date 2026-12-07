import json
import re
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

CLEANED = ROOT / "data" / "interim" / "cleaned"
TRANSFORMED = ROOT / "data" / "interim" / "transformed"
REPORTS = ROOT / "reports"

CATEGORIES = {
    "Concert",
    "Comedy",
    "Tech & Business",
    "Sports",
    "Theater & Culture",
    "Festival",
    "Other",
}

CITY_ALIASES = {
    "dhaka": "Dhaka",
    "chittagong": "Chattogram",
    "chattogram": "Chattogram",
    "sylhet": "Sylhet",
    "rajshahi": "Rajshahi",
    "khulna": "Khulna",
    "cox's bazar": "Cox's Bazar",
    "cox’s bazar": "Cox's Bazar",
    "gopalganj": "Gopalganj",
    "online": "Online",
}


def read_csv(filename):
    return pd.read_csv(
        CLEANED / filename,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )


def require(condition, message):
    if not condition:
        raise ValueError(message)


def normalize(value):
    return " ".join(
        unicodedata.normalize("NFC", value)
        .casefold()
        .strip()
        .split()
    )


def standardize_city(value):
    return CITY_ALIASES.get(
        normalize(value),
        value.strip(),
    )


def parse_date(value):
    if not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}", value
    ):
        raise ValueError(
            f"Invalid date format: {value}"
        )

    return date.fromisoformat(value)


def write_csv(frame, path):
    temporary = path.with_suffix(".csv.tmp")

    frame.to_csv(
        temporary,
        index=False,
        encoding="utf-8",
        lineterminator="\n",
    )

    temporary.replace(path)


def main():
    original = read_csv("events.csv")
    platforms = read_csv("platforms.csv")
    decisions = read_csv(
        "source_audit_decisions.csv"
    )

    require(
        not original.empty,
        "Event dataset is empty.",
    )

    require(
        original.event_id.is_unique,
        "Duplicate event IDs.",
    )

    require(
        platforms.platform_name.is_unique,
        "Duplicate platform names.",
    )

    require(
        platforms.platform_id.is_unique,
        "Duplicate platform IDs.",
    )

    require(
        original.category.isin(CATEGORIES).all(),
        "Invalid event category.",
    )

    for field in [
        "event_id",
        "platform",
        "event_name",
        "category",
        "city",
        "event_date",
        "date_collected",
        "source_url",
    ]:
        require(
            original[field].ne("").all(),
            f"Missing required field: {field}",
        )

    events = original.copy()

    platform_lookup = platforms.set_index(
        "platform_name"
    )["platform_id"]

    events["platform_id"] = events.platform.map(
        platform_lookup
    )

    require(
        events.platform_id.notna().all(),
        "Unregistered event platform.",
    )

    events["original_city"] = events.city

    events["city"] = events.city.map(
        standardize_city
    )

    events["event_date"].map(parse_date)
    events["date_collected"].map(parse_date)

    require(
        events.event_date.between(
            "2023-01-01",
            "2026-12-31",
        ).all(),
        "Event date outside research period.",
    )

    require(
        events.date_collected.le(
            date.today().isoformat()
        ).all(),
        "Collection date is in the future.",
    )

    events["event_status"] = "Unknown"
    events["event_status_source_url"] = ""
    events["event_group_id"] = ""

    events["date_review_required"] = "N"
    events["venue_review_required"] = "N"
    events["platform_review_required"] = "N"
    events["duplicate_review_required"] = "N"

    audit_rows = []

    event_decisions = decisions[
        decisions.dataset.eq("events")
    ]

    for decision in event_decisions.to_dict(
        "records"
    ):
        reference = normalize(
            decision["record_reference"]
        )

        mask = events.event_name.map(
            normalize
        ).eq(reference)

        require(
            int(mask.sum()) == 1,
            "Audit decision must match exactly one event: "
            + decision["record_reference"],
        )

        index = events.index[mask][0]

        field = decision["field_name"]
        action = decision["decision"]
        status = decision["audit_status"]

        if (
            field == "event_status"
            and action == "Set Cancelled During Cleaning"
        ):
            require(
                status == "Verified",
                "Cancellation evidence is not verified.",
            )

            events.loc[
                index, "event_status"
            ] = "Cancelled"

            events.loc[
                index, "event_status_source_url"
            ] = decision["evidence_url"]

        elif (
            field == "event_date"
            and status == "Conflict"
        ):
            events.loc[
                index, "date_review_required"
            ] = "Y"

        elif (
            field == "venue"
            and action == "Retain With Flag"
        ):
            events.loc[
                index, "venue_review_required"
            ] = "Y"

        elif (
            field == "platform"
            and action == "Review Attribution"
        ):
            events.loc[
                index, "platform_review_required"
            ] = "Y"

        audit_rows.append({
            "event_id": events.loc[
                index, "event_id"
            ],
            "event_name": events.loc[
                index, "event_name"
            ],
            "field_name": field,
            "audit_status": status,
            "decision": action,
            "evidence_url": decision["evidence_url"],
            "date_checked": decision["date_checked"],
            "notes": decision["notes"],
        })

    events["event_year"] = (
        events.event_date.str[:4].astype(int)
    )

    events["event_month"] = (
        events.event_date.str[5:7].astype(int)
    )

    events["event_quarter"] = (
        "Q"
        + (
            (events.event_month - 1) // 3 + 1
        ).astype(str)
    )

    events["date_position_at_collection"] = [
        (
            "Before Collection"
            if event_date < collected
            else "After Collection"
            if event_date > collected
            else "Collection Day"
        )
        for event_date, collected in zip(
            events.event_date,
            events.date_collected,
        )
    ]

    candidates = events.copy()

    candidates["normalized_event_name"] = (
        candidates.event_name.map(normalize)
    )

    signature = [
        "normalized_event_name",
        "event_date",
        "city",
    ]

    candidates = candidates[
        candidates.groupby(signature)
        ["platform_id"]
        .transform("nunique")
        .gt(1)
    ].copy()

    events.loc[
        events.event_id.isin(candidates.event_id),
        "duplicate_review_required",
    ] = "Y"

    review_columns = [
        "date_review_required",
        "venue_review_required",
        "platform_review_required",
        "duplicate_review_required",
    ]

    events["review_required"] = (
        events[review_columns]
        .eq("Y")
        .any(axis=1)
        .map({True: "Y", False: "N"})
    )

    require(
        len(events) == len(original),
        "Event record count changed.",
    )

    require(
        events.event_id.is_unique,
        "Duplicate transformed event ID.",
    )

    for field in [
        "event_id",
        "event_name",
        "platform",
        "source_url",
        "event_date",
        "date_collected",
    ]:
        require(
            events[field].equals(original[field]),
            f"Protected field changed: {field}",
        )

    require(
        events.event_status.isin([
            "Scheduled",
            "Completed",
            "Cancelled",
            "Postponed",
            "Unknown",
        ]).all(),
        "Invalid event status.",
    )

    require(
        events.loc[
            events.event_status.ne("Unknown"),
            "event_status_source_url",
        ].ne("").all(),
        "Known event status lacks evidence.",
    )

    output_columns = [
        "event_id",
        "platform_id",
        "platform",
        "event_group_id",
        "event_name",
        "category",
        "city",
        "original_city",
        "venue",
        "event_date",
        "event_year",
        "event_month",
        "event_quarter",
        "event_status",
        "event_status_source_url",
        "date_position_at_collection",
        "date_collected",
        "source_url",
        "date_review_required",
        "venue_review_required",
        "platform_review_required",
        "duplicate_review_required",
        "review_required",
    ]

    events = events[output_columns]

    TRANSFORMED.mkdir(
        parents=True, exist_ok=True
    )

    REPORTS.mkdir(
        parents=True, exist_ok=True
    )

    write_csv(
        events,
        TRANSFORMED / "events.csv",
    )

    write_csv(
        pd.DataFrame(
            audit_rows,
            columns=[
                "event_id",
                "event_name",
                "field_name",
                "audit_status",
                "decision",
                "evidence_url",
                "date_checked",
                "notes",
            ],
        ),
        TRANSFORMED / "event_audit_flags.csv",
    )

    write_csv(
        candidates[[
            "event_id",
            "platform_id",
            "platform",
            "event_name",
            "event_date",
            "city",
            "venue",
            "source_url",
        ]],
        TRANSFORMED / "event_duplicate_candidates.csv",
    )

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": "PASS",
        "input_events": len(original),
        "output_events": len(events),
        "records_removed": 0,
        "unique_platforms": int(
            events.platform_id.nunique()
        ),
        "unique_cities": int(
            events.city.nunique()
        ),
        "standardized_city_rows": int(
            events.city.ne(events.original_city).sum()
        ),
        "event_status_counts": (
            events.event_status.value_counts().to_dict()
        ),
        "category_counts": (
            events.category.value_counts().to_dict()
        ),
        "year_counts": (
            events.event_year.astype(str)
            .value_counts().sort_index().to_dict()
        ),
        "date_review_required": int(
            events.date_review_required.eq("Y").sum()
        ),
        "venue_review_required": int(
            events.venue_review_required.eq("Y").sum()
        ),
        "platform_review_required": int(
            events.platform_review_required.eq("Y").sum()
        ),
        "duplicate_review_required": int(
            events.duplicate_review_required.eq("Y").sum()
        ),
        "total_events_requiring_review": int(
            events.review_required.eq("Y").sum()
        ),
        "event_groups_assigned": int(
            events.event_group_id.ne("").sum()
        ),
        "audit_decisions_processed": len(audit_rows),
        "source_content_reverified": False,
    }

    (REPORTS / "event_transformation_report.json").write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("Event transformation: PASSED")
    print("Input events:", len(original))
    print("Output events:", len(events))
    print("Records removed: 0")
    print("Platforms:", report["unique_platforms"])
    print("Cities:", report["unique_cities"])
    print(
        "Audit decisions processed:",
        len(audit_rows),
    )

    print("\nEvent status distribution:")
    print(
        events.event_status
        .value_counts().to_string()
    )

    print("\nEvents requiring review:")
    print(
        events.loc[
            events.review_required.eq("Y"),
            [
                "event_id",
                "event_name",
                *review_columns,
            ],
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
