import csv
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"

VERIFICATION_DATE = "2026-12-07"

REVIEWED_SOURCES = {
    "Quicket": {
        "url": "https://quicket.com.bd/",
        "locator": "Homepage and event listings",
        "summary": "Official event ticketing and organizer services.",
    },
    "Tickify": {
        "url": "https://tickify.live/about",
        "locator": "About Tickify",
        "summary": "Bangladesh event booking and organizer services.",
    },
    "Ticket Tomorrow": {
        "url": "https://www.tickettomorrow.com.bd/",
        "locator": "Featured Events and Past Events",
        "summary": "Upcoming and historical event listings.",
    },
    "Tickyto": {
        "url": "https://tickyto.com/about-us",
        "locator": "About Us",
        "summary": "Event booking and organizer management services.",
    },
    "Shohoz": {
        "url": "https://www.shohoz.com/event-tickets/",
        "locator": "Past Events and Event Ticket sections",
        "summary": "Event ticketing service and historical event listings.",
    },
}

SOURCE_COLUMNS = [
    "source_id",
    "source_url",
    "source_type",
    "publisher",
    "published_date",
    "accessed_at",
    "access_date",
    "retrieval_status",
    "verification_status",
    "snapshot_path",
    "content_hash",
    "notes",
]

EVIDENCE_COLUMNS = [
    "dataset_name",
    "record_id",
    "field_name",
    "source_id",
    "evidence_locator",
    "observed_value",
    "verification_status",
    "checked_at",
    "checked_date",
    "notes",
]


def read_csv(path):
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


def write_csv(path, columns, rows):
    if path.exists():
        existing = read_csv(path)

        if existing == rows:
            return

        raise FileExistsError(
            f"Refusing to overwrite changed register: {path}"
        )

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(rows)


def hostname(url):
    return (urlsplit(url).hostname or "").removeprefix("www.")


def validate_inputs(platforms, discovery):
    platform_ids = [
        row["platform_id"]
        for row in platforms
    ]

    source_ids = [
        row["source_id"]
        for row in discovery
    ]

    if len(platform_ids) != len(set(platform_ids)):
        raise ValueError("Duplicate platform IDs detected.")

    if len(source_ids) != len(set(source_ids)):
        raise ValueError("Duplicate source IDs detected.")

    expected_pairs = {
        (row["platform_id"], row["source_id"])
        for row in platforms
    }

    observed_pairs = {
        (row["platform_id"], row["source_id"])
        for row in discovery
    }

    if expected_pairs != observed_pairs:
        raise ValueError("Platform-source relationship mismatch.")


def build_registers():
    platforms = read_csv(
        RAW / "platforms.csv"
    )

    discovery = read_csv(
        RAW / "platform_source_discovery.csv"
    )

    validate_inputs(platforms, discovery)

    platform_lookup = {
        row["platform_id"]: row
        for row in platforms
    }

    sources = []
    evidence = []

    for item in discovery:
        platform = platform_lookup[
            item["platform_id"]
        ]

        platform_name = platform["platform_name"]

        if platform_name not in REVIEWED_SOURCES:
            raise ValueError(
                f"No reviewed source for {platform_name}"
            )

        reviewed = REVIEWED_SOURCES[platform_name]

        if item["source_url"] != reviewed["url"]:
            raise ValueError(
                f"Source URL mismatch for {platform_name}"
            )

        if item["verification_status"] != "Verified":
            raise ValueError(
                f"Unverified discovery record for {platform_name}"
            )

        if hostname(platform["official_url"]) != hostname(
            item["source_url"]
        ):
            raise ValueError(
                f"Official domain mismatch for {platform_name}"
            )

        sources.append({
            "source_id": item["source_id"],
            "source_url": item["source_url"],
            "source_type": item["source_type"],
            "publisher": platform_name,
            "published_date": "",
            "accessed_at": "",
            "access_date": VERIFICATION_DATE,
            "retrieval_status": "Accessible",
            "verification_status": "Verified",
            "snapshot_path": "",
            "content_hash": "",
            "notes": (
                "Official web content reviewed through web research. "
                "Exact retrieval timestamp and local snapshot unavailable."
            ),
        })

        for field in ["platform_name", "official_url"]:
            evidence.append({
                "dataset_name": "platforms",
                "record_id": platform["platform_id"],
                "field_name": field,
                "source_id": item["source_id"],
                "evidence_locator": reviewed["locator"],
                "observed_value": platform[field],
                "verification_status": "Verified",
                "checked_at": "",
                "checked_date": VERIFICATION_DATE,
                "notes": reviewed["summary"],
            })

    source_ids = {
        row["source_id"]
        for row in sources
    }

    evidence_keys = [
        (
            row["dataset_name"],
            row["record_id"],
            row["field_name"],
            row["source_id"],
        )
        for row in evidence
    ]

    if len(evidence_keys) != len(set(evidence_keys)):
        raise ValueError("Duplicate evidence records detected.")

    if any(
        row["source_id"] not in source_ids
        for row in evidence
    ):
        raise ValueError("Orphan evidence source detected.")

    write_csv(
        INTERIM / "sources.csv",
        SOURCE_COLUMNS,
        sources
    )

    write_csv(
        INTERIM / "evidence.csv",
        EVIDENCE_COLUMNS,
        evidence
    )

    print("Source register generation: PASSED")
    print(f"Platforms processed: {len(platforms)}")
    print(f"Source records: {len(sources)}")
    print(f"Evidence records: {len(evidence)}")
    print("Duplicate evidence keys: 0")
    print("Orphan evidence sources: 0")


if __name__ == "__main__":
    build_registers()
