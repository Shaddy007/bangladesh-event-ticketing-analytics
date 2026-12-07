from datetime import date

from scripts.validation.validate_csv import (
    FEATURES,
    SCHEMAS,
    check_feature_coverage,
    check_links,
    is_valid_price,
    is_valid_url,
    parse_iso_date,
    read_dataset,
    validate,
)


def test_valid_iso_date():
    assert parse_iso_date("2024-02-29") == date(2024, 2, 29)


def test_invalid_iso_dates():
    assert parse_iso_date("2025-02-29") is None
    assert parse_iso_date("07-12-2026") is None
    assert parse_iso_date("2026-13-01") is None
    assert parse_iso_date("") is None


def test_valid_url_format():
    assert is_valid_url("https://example.com")
    assert is_valid_url("http://example.com/events")


def test_invalid_url_format():
    assert not is_valid_url("")
    assert not is_valid_url("invalid-url")
    assert not is_valid_url("ftp://example.com")
    assert not is_valid_url("https://")
    assert not is_valid_url("https://example.com/a b")


def test_valid_prices():
    assert is_valid_price("0")
    assert is_valid_price("500")
    assert is_valid_price("15000")


def test_invalid_prices():
    assert not is_valid_price("-500")
    assert not is_valid_price("500.50")
    assert not is_valid_price("500 BDT")
    assert not is_valid_price("Free")
    assert not is_valid_price("")
    assert not is_valid_price("2147483648")


def test_missing_csv_file(tmp_path):
    issues = []

    rows = read_dataset(
        tmp_path / "events.csv",
        "events.csv",
        lambda *args: issues.append(args),
    )

    assert rows == []
    assert any(
        issue[4] == "MISSING_FILE"
        for issue in issues
    )


def test_invalid_csv_header(tmp_path):
    path = tmp_path / "events.csv"

    path.write_text(
        "invalid_column,another_column\n",
        encoding="utf-8",
    )

    issues = []

    read_dataset(
        path,
        "events.csv",
        lambda *args: issues.append(args),
    )

    assert any(
        issue[4] == "INVALID_HEADER"
        for issue in issues
    )


def test_empty_csv_dataset(tmp_path):
    path = tmp_path / "events.csv"

    path.write_text(
        ",".join(SCHEMAS["events.csv"]) + "\n",
        encoding="utf-8",
    )

    issues = []

    read_dataset(
        path,
        "events.csv",
        lambda *args: issues.append(args),
    )

    assert any(
        issue[4] == "EMPTY_DATASET"
        for issue in issues
    )


def test_invalid_csv_row_length(tmp_path):
    path = tmp_path / "events.csv"

    path.write_text(
        ",".join(SCHEMAS["events.csv"])
        + "\n"
        + "TEST_VALUE\n",
        encoding="utf-8",
    )

    issues = []

    read_dataset(
        path,
        "events.csv",
        lambda *args: issues.append(args),
    )

    assert any(
        issue[4] == "INVALID_ROW_LENGTH"
        for issue in issues
    )


def test_valid_foreign_key():
    issues = []

    check_links(
        {"TEST_PARENT"},
        [(2, {"event_id": "TEST_PARENT"})],
        lambda *args: issues.append(args),
    )

    assert issues == []


def test_orphan_foreign_key():
    issues = []

    check_links(
        {"TEST_PARENT"},
        [(2, {"event_id": "MISSING_PARENT"})],
        lambda *args: issues.append(args),
    )

    assert any(
        issue[4] == "ORPHAN_FOREIGN_KEY"
        for issue in issues
    )


def test_complete_feature_matrix():
    issues = []

    rows = [
        (
            index + 2,
            {
                "platform": "TEST_PLATFORM",
                "feature": feature,
            },
        )
        for index, feature in enumerate(sorted(FEATURES))
    ]

    check_feature_coverage(
        rows,
        lambda *args: issues.append(args),
    )

    assert issues == []


def test_incomplete_feature_matrix():
    issues = []

    rows = [
        (
            2,
            {
                "platform": "TEST_PLATFORM",
                "feature": "bKash Payment",
            },
        )
    ]

    check_feature_coverage(
        rows,
        lambda *args: issues.append(args),
    )

    assert any(
        issue[4] == "INCOMPLETE_FEATURE_MATRIX"
        for issue in issues
    )


def test_validation_fails_when_datasets_are_missing(tmp_path):
    report = validate(tmp_path)

    assert report["status"] == "FAIL"
    assert report["total_rows_parsed"] == 0
    assert report["total_errors"] == len(SCHEMAS)
    assert report["source_content_verified"] is False
