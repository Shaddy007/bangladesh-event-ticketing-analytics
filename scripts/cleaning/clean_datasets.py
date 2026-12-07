import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
CLEANED = INTERIM / "cleaned"
REPORTS = ROOT / "reports"

DATASETS = {
    "platforms.csv": ["platform_id"],
    "events.csv": ["event_id"],
    "ticket_tiers.csv": ["tier_id"],
    "incidents.csv": ["incident_id"],
    "platform_features.csv": ["platform", "feature"],
    "app_registry.csv": ["platform_id"],
    "reviews.csv": ["review_id"],
    "platform_source_discovery.csv": ["source_id"],
    "ticket_price_evidence.csv": ["tier_id"],
    "incident_evidence.csv": ["incident_id"],
    "platform_feature_evidence.csv": ["platform", "feature"],
    "review_collection_status.csv": ["platform_id"],
    "source_audit_decisions.csv": [
        "dataset",
        "record_reference",
        "field_name",
        "evidence_url",
    ],
}

PROTECTED_COLUMNS = {
    "source_url",
    "evidence_url",
    "official_url",
    "official_evidence_url",
    "store_url",
    "package_id",
    "app_package_id",
    "review_text",
}

IMMUTABLE_NUMERIC_COLUMNS = {
    "price_bdt",
    "group_size",
    "rating",
}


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


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def raw_fingerprints():
    return {
        path.relative_to(ROOT).as_posix(): sha256(path)
        for path in sorted(RAW.rglob("*.csv"))
    }


def verify_raw_manifest():
    manifest = read_csv(
        INTERIM / "raw_data_manifest.csv"
    )

    require(
        manifest.file_path.is_unique,
        "Duplicate paths in raw data manifest.",
    )

    expected = dict(zip(
        manifest.file_path,
        manifest.sha256,
    ))

    current = raw_fingerprints()

    require(
        set(expected) == set(current),
        "Raw file inventory changed since the source audit.",
    )

    changed = [
        path for path in expected
        if expected[path].lower() != current[path]
    ]

    require(
        not changed,
        f"Raw file fingerprints changed: {changed}",
    )

    return current


def is_protected(column):
    return (
        column in PROTECTED_COLUMNS
        or column in IMMUTABLE_NUMERIC_COLUMNS
        or column.endswith("_id")
        or column.endswith("_url")
    )


def normalize_text(value):
    return unicodedata.normalize(
        "NFC",
        value
    ).strip()


def validate_keys(df, keys, filename):
    require(
        set(keys).issubset(df.columns),
        f"Missing key columns: {filename}",
    )

    require(
        df[keys].ne("").all().all(),
        f"Blank key detected: {filename}",
    )

    require(
        not df.duplicated(keys).any(),
        f"Duplicate key detected: {filename}",
    )


def clean_dataset(filename, keys):
    original = read_csv(RAW / filename)

    validate_keys(original, keys, filename)

    cleaned = original.copy()
    changes = []

    for column in cleaned.columns:
        if is_protected(column):
            continue

        normalized = cleaned[column].map(
            normalize_text
        )

        changed_count = int(
            cleaned[column].ne(normalized).sum()
        )

        if changed_count:
            changes.append({
                "dataset": filename,
                "column": column,
                "operation": "Unicode NFC and outer whitespace normalization",
                "changed_cells": changed_count,
            })

        cleaned[column] = normalized

    validate_keys(cleaned, keys, filename)

    require(
        len(cleaned) == len(original),
        f"Record count changed: {filename}",
    )

    require(
        list(cleaned.columns) == list(original.columns),
        f"Column definitions changed: {filename}",
    )

    for column in original.columns:
        if is_protected(column):
            require(
                original[column].equals(cleaned[column]),
                f"Protected field changed: {filename}.{column}",
            )

    require(
        not cleaned.duplicated().any(),
        f"Duplicate rows require manual review: {filename}",
    )

    summary = {
        "dataset": filename,
        "input_records": len(original),
        "output_records": len(cleaned),
        "records_removed": 0,
        "columns": len(cleaned.columns),
        "modified_cells": sum(
            item["changed_cells"]
            for item in changes
        ),
        "blank_cells_before": int(
            original.eq("").sum().sum()
        ),
        "blank_cells_after": int(
            cleaned.eq("").sum().sum()
        ),
        "status": "PASS",
    }

    return cleaned, summary, changes


def compare_frames(left, right, columns, keys):
    pd.testing.assert_frame_equal(
        left[columns]
        .sort_values(keys)
        .reset_index(drop=True),
        right[columns]
        .sort_values(keys)
        .reset_index(drop=True),
    )


def validate_relationships(data):
    platforms = data["platforms.csv"]
    events = data["events.csv"]
    tiers = data["ticket_tiers.csv"]
    prices = data["ticket_price_evidence.csv"]
    incidents = data["incidents.csv"]
    incident_evidence = data["incident_evidence.csv"]
    features = data["platform_features.csv"]
    feature_evidence = data["platform_feature_evidence.csv"]
    discovery = data["platform_source_discovery.csv"]
    apps = data["app_registry.csv"]
    reviews = data["reviews.csv"]
    review_status = data["review_collection_status.csv"]

    require(
        platforms.platform_name.is_unique,
        "Duplicate platform names.",
    )

    require(
        events.platform.isin(platforms.platform_name).all(),
        "Unregistered event platform.",
    )

    require(
        tiers.event_id.isin(events.event_id).all(),
        "Orphan ticket tiers.",
    )

    require(
        set(features.platform) == set(platforms.platform_name),
        "Feature platform mismatch.",
    )

    require(
        set(apps.platform_id) == set(platforms.platform_id),
        "Application registry mismatch.",
    )

    require(
        reviews.platform_id.isin(platforms.platform_id).all(),
        "Orphan review platform.",
    )

    require(
        set(review_status.platform_id) == set(platforms.platform_id),
        "Review collection status mismatch.",
    )

    require(
        set(platforms[["platform_id", "source_id"]]
            .itertuples(index=False, name=None))
        == set(discovery[["platform_id", "source_id"]]
            .itertuples(index=False, name=None)),
        "Platform source relationship mismatch.",
    )

    compare_frames(
        tiers,
        prices,
        list(tiers.columns),
        ["tier_id"],
    )

    compare_frames(
        features,
        feature_evidence,
        list(features.columns),
        ["platform", "feature"],
    )

    compare_frames(
        incidents,
        incident_evidence,
        ["incident_id", "source_url"],
        ["incident_id"],
    )

    links = prices.merge(
        events[["event_id", "source_url"]],
        on="event_id",
        how="left",
        validate="many_to_one",
        suffixes=("_price", "_event"),
    )

    require(
        links.source_url_price.eq(
            links.source_url_event
        ).all(),
        "Price-to-event source relationship mismatch.",
    )

    return True


def main():
    raw_before = verify_raw_manifest()

    cleaned_data = {}
    summaries = []
    all_changes = []

    for filename, keys in DATASETS.items():
        frame, summary, changes = clean_dataset(
            filename,
            keys
        )

        cleaned_data[filename] = frame
        summaries.append(summary)
        all_changes.extend(changes)

    validate_relationships(cleaned_data)

    CLEANED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    for filename, frame in cleaned_data.items():
        path = CLEANED / filename
        temporary = path.with_suffix(".csv.tmp")

        frame.to_csv(
            temporary,
            index=False,
            encoding="utf-8",
            lineterminator="\n",
        )

        temporary.replace(path)

        pd.testing.assert_frame_equal(
            frame,
            read_csv(path),
        )

    summary_df = pd.DataFrame(summaries)

    summary_df.to_csv(
        REPORTS / "cleaning_summary.csv",
        index=False,
        encoding="utf-8",
    )

    pd.DataFrame(
        all_changes,
        columns=[
            "dataset",
            "column",
            "operation",
            "changed_cells",
        ],
    ).to_csv(
        REPORTS / "cleaning_change_log.csv",
        index=False,
        encoding="utf-8",
    )

    require(
        raw_before == raw_fingerprints(),
        "Raw data changed during cleaning.",
    )

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": "PASS",
        "scope": "Basic staging normalization",
        "datasets_processed": len(summaries),
        "total_input_records": int(
            summary_df.input_records.sum()
        ),
        "total_output_records": int(
            summary_df.output_records.sum()
        ),
        "records_removed": 0,
        "modified_cells": int(
            summary_df.modified_cells.sum()
        ),
        "raw_data_unchanged": True,
        "relationships_validated": True,
        "source_content_reverified": False,
        "business_transformations_applied": False,
        "dataset_details": summaries,
    }

    (REPORTS / "data_cleaning_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("Data cleaning pipeline: PASSED")
    print("Datasets processed:", len(summaries))
    print("Input records:", report["total_input_records"])
    print("Output records:", report["total_output_records"])
    print("Records removed:", report["records_removed"])
    print("Modified cells:", report["modified_cells"])
    print("Raw data unchanged: True")
    print("Relationships validated: True")

    print()
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
