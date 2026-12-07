import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
REPORTS = ROOT / "reports"


def read(name):
    return pd.read_csv(
        RAW / name,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(df, columns, name):
    require(
        not df.duplicated(columns).any(),
        f"Duplicate key in {name}: {columns}",
    )


def match(left, right, columns):
    pd.testing.assert_frame_equal(
        left[columns].sort_values(columns)
        .reset_index(drop=True),
        right[columns].sort_values(columns)
        .reset_index(drop=True),
    )


def normalize(value):
    return " ".join(value.casefold().split())


def valid_url(value):
    try:
        url = urlsplit(value)
        return (
            url.scheme in {"https", "http"}
            and bool(url.hostname)
            and url.username is None
            and url.password is None
            and not any(c.isspace() for c in value)
        )
    except ValueError:
        return False


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    platforms = read("platforms.csv")
    discovery = read("platform_source_discovery.csv")
    events = read("events.csv")
    tiers = read("ticket_tiers.csv")
    prices = read("ticket_price_evidence.csv")
    incidents = read("incidents.csv")
    incident_evidence = read("incident_evidence.csv")
    features = read("platform_features.csv")
    feature_evidence = read("platform_feature_evidence.csv")
    reviews = read("reviews.csv")
    apps = read("app_registry.csv")
    decisions = read("source_audit_decisions.csv")

    datasets = {
        "platforms": platforms,
        "events": events,
        "ticket_tiers": tiers,
        "incidents": incidents,
        "platform_features": features,
        "reviews": reviews,
    }

    keys = {
        "platforms": ["platform_id"],
        "events": ["event_id"],
        "ticket_tiers": ["tier_id"],
        "incidents": ["incident_id"],
        "platform_features": ["platform", "feature"],
        "reviews": ["review_id"],
    }

    for name, df in datasets.items():
        unique(df, keys[name], name)
        require(
            df[keys[name]].ne("").all().all(),
            f"Blank primary key in {name}",
        )

    unique(platforms, ["platform_name"], "platforms")
    unique(events, ["source_url"], "events")
    unique(prices, ["tier_id"], "price evidence")
    unique(
        incident_evidence,
        ["incident_id"],
        "incident evidence",
    )
    unique(
        feature_evidence,
        ["platform", "feature"],
        "feature evidence",
    )

    require(
        events.platform.isin(platforms.platform_name).all(),
        "Unregistered event platform",
    )
    require(
        tiers.event_id.isin(events.event_id).all(),
        "Orphan ticket tier",
    )
    require(
        set(platforms.platform_id) == set(apps.platform_id),
        "Application registry mismatch",
    )
    require(
        set(platforms.platform_name) == set(features.platform),
        "Feature platform mismatch",
    )
    require(
        features.feature.nunique() == 12
        and features.groupby("platform")
        .feature.nunique().eq(12).all(),
        "Incomplete feature matrix",
    )
    require(
        features.available.isin(["Y", "N", "Unknown"]).all(),
        "Invalid feature status",
    )
    require(
        tiers.sold_out.isin(["Y", "N", "Unknown"]).all(),
        "Invalid ticket availability",
    )
    require(
        tiers.price_bdt.str.fullmatch(r"[0-9]+").all(),
        "Invalid price",
    )

    match(tiers, prices, list(tiers.columns))
    match(features, feature_evidence, list(features.columns))
    match(
        incidents,
        incident_evidence,
        ["incident_id", "source_url"],
    )

    event_lookup = events.set_index("event_id")

    for row in prices.itertuples(index=False):
        require(
            event_lookup.loc[row.event_id, "source_url"]
            == row.source_url,
            f"Incorrect event link: {row.tier_id}",
        )

    priced_ids = set(tiers.event_id)

    missing_prices = events[
        ~events.event_id.isin(priced_ids)
    ].copy()

    duplicate_scan = events.copy()
    duplicate_scan["normalized_name"] = (
        duplicate_scan.event_name.map(normalize)
    )

    signature = [
        "normalized_name",
        "event_date",
        "city",
    ]

    duplicate_candidates = duplicate_scan[
        duplicate_scan.duplicated(signature, keep=False)
    ].sort_values(signature)

    external_incidents = incidents[
        ~incidents.platform.isin(platforms.platform_name)
        & incidents.platform.ne("Unknown")
    ].copy()

    evidence_rows = []

    def add_evidence(
        dataset, record_id, field, value, url,
        observed_date="", locator="", notes=""
    ):
        require(valid_url(url), f"Invalid source URL: {url}")

        source_key = "AUD_" + hashlib.sha256(
            url.encode("utf-8")
        ).hexdigest()[:16]

        evidence_rows.append({
            "dataset_name": dataset,
            "record_id": record_id,
            "field_name": field,
            "observed_value": value,
            "source_key": source_key,
            "source_url": url,
            "original_observation_date": observed_date,
            "evidence_locator": locator,
            "audit_status": "Pending",
            "notes": notes,
        })

    for row in platforms.to_dict("records"):
        source = discovery[
            discovery.source_id.eq(row["source_id"])
        ]
        require(len(source) == 1, "Platform source mismatch")
        url = source.iloc[0]["source_url"]

        for field in ["platform_name", "official_url"]:
            add_evidence(
                "platforms", row["platform_id"],
                field, row[field], url,
                row["date_verified"],
                "Official platform information",
            )

    for row in events.to_dict("records"):
        for field in [
            "event_name", "event_date", "city", "venue",
            "platform", "category",
        ]:
            if row[field]:
                add_evidence(
                    "events", row["event_id"],
                    field, row[field], row["source_url"],
                    row["date_collected"],
                    "Event listing",
                    (
                        "Analyst classification"
                        if field == "category"
                        else "Listing attribution; not proof of occurrence"
                    ),
                )

    for row in prices.to_dict("records"):
        actual_url = row["source_url"]

        override = re.search(
            r"pricing evidence URL (https?://\S+)",
            row["notes"],
        )

        if override:
            actual_url = override.group(1)

        for field in [
            "tier_name", "tier_type", "price_bdt",
            "sold_out", "group_size",
        ]:
            if row[field]:
                add_evidence(
                    "ticket_tiers", row["tier_id"],
                    field, row[field], actual_url,
                    row["date_checked"],
                    row["evidence_locator"],
                    row["notes"],
                )

    incident_extra = incident_evidence.set_index("incident_id")

    for row in incidents.to_dict("records"):
        extra = incident_extra.loc[row["incident_id"]]

        for field in [
            "incident_date", "event_name", "platform",
            "issue_type", "description", "severity",
        ]:
            if row[field]:
                add_evidence(
                    "incidents", row["incident_id"],
                    field, row[field], row["source_url"],
                    extra["date_checked"],
                    "Primary news report",
                    (
                        "Analyst classification"
                        if field in {"severity", "issue_type"}
                        else "Preserve reported or alleged status"
                    ),
                )

        for field in ["reported_on", "verification_status"]:
            add_evidence(
                "incidents", row["incident_id"],
                field, extra[field], row["source_url"],
                extra["date_checked"],
                "Primary news report",
            )

    platform_lookup = platforms.set_index("platform_name")

    for row in feature_evidence.to_dict("records"):
        record_id = (
            platform_lookup.loc[row["platform"], "platform_id"]
            + "::" + row["feature"]
        )

        for field in ["available", "applicability"]:
            add_evidence(
                "platform_features", record_id,
                field, row[field], row["evidence_url"],
                row["date_checked"],
                row["feature"], row["notes"],
            )

    for row in reviews.to_dict("records"):
        for field in ["rating", "review_date", "relevance_status"]:
            if row[field]:
                add_evidence(
                    "reviews", row["review_id"],
                    field, row[field], row["source_url"],
                    row["date_collected"],
                )

    evidence = pd.DataFrame(evidence_rows)

    inventory = (
        evidence.groupby(
            ["source_key", "source_url"],
            as_index=False,
        )
        .agg(
            field_references=("field_name", "size"),
            datasets=(
                "dataset_name",
                lambda x: "; ".join(sorted(set(x))),
            ),
        )
    )

    unique(inventory, ["source_key"], "source inventory")

    inventory["retrieval_status"] = "Not Rechecked"
    inventory["verification_status"] = "Pending"

    supplementary = []

    for path in sorted(
        RAW.glob("incident_supplementary_sources*.csv")
    ):
        df = read(path.name)
        require(
            df.incident_id.isin(incidents.incident_id).all(),
            f"Orphan supplementary incident source: {path.name}",
        )
        df["origin_file"] = path.name
        supplementary.append(df)

    if supplementary:
        supplementary = pd.concat(
            supplementary, ignore_index=True
        ).drop_duplicates()

    INTERIM.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    outputs = {
        "source_audit_inventory.csv": inventory,
        "field_evidence_index.csv": evidence,
        "events_without_prices.csv": missing_prices,
        "potential_duplicate_events.csv": duplicate_candidates,
        "external_platform_incidents.csv": external_incidents,
    }

    if isinstance(supplementary, pd.DataFrame):
        outputs["incident_supplementary_evidence.csv"] = (
            supplementary
        )

    for filename, frame in outputs.items():
        frame.to_csv(
            INTERIM / filename,
            index=False,
            encoding="utf-8",
        )

    files = sorted(RAW.rglob("*.csv"))

    manifest = pd.DataFrame([
        {
            "file_path": path.relative_to(ROOT).as_posix(),
            "sha256": fingerprint(path),
            "file_size_bytes": path.stat().st_size,
        }
        for path in files
    ])

    manifest.to_csv(
        INTERIM / "raw_data_manifest.csv",
        index=False,
        encoding="utf-8",
    )

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "local_integrity_status": "PASS",
        "full_source_audit_status": "INCOMPLETE",
        "live_source_verification_performed_by_script": False,
        "dataset_counts": {
            name: len(df) for name, df in datasets.items()
        },
        "events_with_prices": len(priced_ids),
        "events_without_prices": len(missing_prices),
        "pricing_coverage_pct": round(
            100 * len(priced_ids) / len(events), 2
        ),
        "feature_status_counts": dict(Counter(features.available)),
        "unknown_incident_platforms": int(
            incidents.platform.eq("Unknown").sum()
        ),
        "external_platform_incidents": len(external_incidents),
        "potential_duplicate_event_rows": len(duplicate_candidates),
        "indexed_core_source_urls": len(inventory),
        "field_evidence_references": len(evidence),
        "targeted_audit_decisions": len(decisions),
        "audit_decision_status_counts": dict(
            Counter(decisions.audit_status)
        ),
    }

    (REPORTS / "source_audit_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("Local dataset audit: PASSED")

    for name, df in datasets.items():
        print(f"{name}: {len(df)}")

    print("Events with prices:", len(priced_ids))
    print("Events without prices:", len(missing_prices))
    print("Indexed core source URLs:", len(inventory))
    print("Field evidence references:", len(evidence))
    print("Targeted audit decisions:", len(decisions))
    print("Full source audit: INCOMPLETE")


if __name__ == "__main__":
    main()
