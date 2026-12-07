import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from scipy import stats


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
SQL = ROOT / "reports" / "sql-analysis"
OUTPUT = ROOT / "reports" / "python-analysis"
TABLES = OUTPUT / "tables"
FIGURES = OUTPUT / "figures"
NOTEBOOKS = ROOT / "notebooks"

CORE_TABLES = [
    "sources",
    "platforms",
    "events",
    "ticket_tiers",
    "incidents",
    "platform_features",
    "reviews",
    "themes",
    "review_themes",
    "evidence",
]

sns.set_theme(style="whitegrid")

generated_tables = []
generated_figures = []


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


def save_table(frame, filename):
    path = TABLES / filename

    frame.to_csv(
        path,
        index=False,
        encoding="utf-8",
    )

    generated_tables.append(filename)


def save_figure(fig, filename):
    fig.tight_layout()

    fig.savefig(
        FIGURES / filename,
        dpi=200,
        bbox_inches="tight",
    )

    plt.close(fig)

    generated_figures.append(filename)


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def numeric(series, optional=False):
    if optional:
        series = series.replace("", np.nan)

    return pd.to_numeric(
        series,
        errors="raise",
    )


def json_value(value):
    if isinstance(value, np.generic):
        return value.item()

    return value


# ======================================================
# 1. DATA LOADING AND VALIDATION
# ======================================================

def load_data():
    phase_04 = json.loads(
        (SQL / "phase_04_sql_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    require(
        phase_04["status"] == "PASS",
        "Phase 04 SQL analysis did not pass.",
    )

    require(
        phase_04["queries_passed"] == 40,
        "Incomplete SQL analysis.",
    )

    frames = {
        name: read_csv(DATA / f"{name}.csv")
        for name in CORE_TABLES
    }

    expected = phase_04["database_table_counts"]

    for name, frame in frames.items():
        require(
            len(frame) == expected[name],
            f"Dataset count mismatch: {name}",
        )

    keys = {
        "sources": ["source_id"],
        "platforms": ["platform_id"],
        "events": ["event_id"],
        "ticket_tiers": ["tier_id"],
        "incidents": ["incident_id"],
        "platform_features": [
            "platform_id",
            "feature",
        ],
        "reviews": ["review_id"],
        "themes": ["theme_id"],
        "review_themes": [
            "review_id",
            "theme_id",
        ],
    }

    for name, columns in keys.items():
        frame = frames[name]

        require(
            frame[columns].ne("").all().all(),
            f"Blank primary key: {name}",
        )

        require(
            not frame.duplicated(columns).any(),
            f"Duplicate primary key: {name}",
        )

    platforms = frames["platforms"]
    events = frames["events"]
    tiers = frames["ticket_tiers"]

    require(
        events.platform_id.isin(
            platforms.platform_id
        ).all(),
        "Orphan event platform.",
    )

    require(
        tiers.event_id.isin(
            events.event_id
        ).all(),
        "Orphan ticket tier.",
    )

    require(
        frames["platform_features"].available.isin(
            ["Y", "N", "Unknown"]
        ).all(),
        "Invalid feature availability.",
    )

    require(
        frames["reviews"].empty,
        "New reviews require separate validation.",
    )

    sources = frames["sources"]

    for name, frame in frames.items():
        if "source_id" in frame.columns:
            require(
                frame.source_id.isin(
                    sources.source_id
                ).all(),
                f"Orphan source reference: {name}",
            )

    inventory = pd.DataFrame([
        {
            "dataset": name,
            "records": len(frame),
            "columns": len(frame.columns),
            "blank_cells": int(
                frame.eq("").sum().sum()
            ),
            "duplicate_rows": int(
                frame.duplicated().sum()
            ),
            "sha256": sha256(
                DATA / f"{name}.csv"
            ),
        }
        for name, frame in frames.items()
    ])

    save_table(
        inventory,
        "dataset_inventory.csv",
    )

    print("Dataset loading and integrity: PASSED")

    return frames


# ======================================================
# 2. ANALYTICAL DATA MODEL
# ======================================================

def build_model(frames):
    platforms = frames["platforms"]

    event_context = read_csv(
        DATA / "event_analysis_context.csv"
    )

    price_context = read_csv(
        DATA / "ticket_price_analysis_context.csv"
    )

    incident_context = read_csv(
        DATA / "incident_platform_context.csv"
    )

    context_checks = [
        (
            frames["events"],
            event_context,
            "event_id",
        ),
        (
            frames["ticket_tiers"],
            price_context,
            "tier_id",
        ),
        (
            frames["incidents"],
            incident_context,
            "incident_id",
        ),
    ]

    for base, context, key in context_checks:
        require(
            context[key].is_unique,
            f"Duplicate context key: {key}",
        )

        require(
            set(base[key]) == set(context[key]),
            f"Context key mismatch: {key}",
        )

    events = frames["events"].merge(
        platforms[[
            "platform_id",
            "platform_name",
        ]],
        on="platform_id",
        validate="many_to_one",
    )

    events = events.merge(
        event_context[[
            "event_id",
            "date_review_required",
            "venue_review_required",
            "platform_review_required",
            "duplicate_review_required",
            "review_required",
        ]],
        on="event_id",
        validate="one_to_one",
    )

    events["event_date"] = pd.to_datetime(
        events.event_date,
        format="%Y-%m-%d",
        errors="raise",
    )

    events["event_year"] = (
        events.event_date.dt.year
    )

    events["event_month"] = (
        events.event_date.dt.to_period("M")
        .astype(str)
    )

    prices = frames["ticket_tiers"].merge(
        price_context[[
            "tier_id",
            "event_id",
            "offering_kind",
            "individual_comparison_candidate",
            "listed_price_bdt",
        ]],
        on=["tier_id", "event_id"],
        validate="one_to_one",
    )

    require(
        len(prices) == len(frames["ticket_tiers"]),
        "Price context event mismatch.",
    )

    prices["price_bdt"] = numeric(
        prices.price_bdt
    )

    require(
        prices.price_bdt.eq(
            numeric(prices.listed_price_bdt)
        ).all(),
        "Listed price differs from context.",
    )

    require(
        prices.price_bdt.ge(0).all(),
        "Negative ticket price.",
    )

    prices["service_fee_bdt"] = numeric(
        prices.service_fee_bdt,
        optional=True,
    )

    prices["group_size"] = numeric(
        prices.group_size,
        optional=True,
    )

    prices = prices.merge(
        events[[
            "event_id",
            "event_name",
            "platform_id",
            "platform_name",
            "category",
            "city",
            "event_date",
            "event_year",
            "event_status",
            "date_review_required",
            "platform_review_required",
        ]],
        on="event_id",
        validate="many_to_one",
    )

    valid_fee = (
        prices.service_fee_bdt.notna()
        & prices.price_basis.eq("Base")
    )

    prices["price_plus_documented_fee_bdt"] = (
        prices.price_bdt + prices.service_fee_bdt
    ).where(valid_fee)

    prices["service_fee_pct"] = (
        100 * prices.service_fee_bdt
        / prices.price_bdt.replace(0, np.nan)
    ).where(valid_fee)

    valid_group = (
        prices.group_size.gt(0)
        & prices.offering_kind.isin([
            "Individual Admission",
            "Group or Promotional Bundle",
        ])
    )

    prices["listed_price_per_person_bdt"] = (
        prices.price_bdt
        / prices.group_size.where(valid_group)
    )

    individual = prices[
        prices.individual_comparison_candidate.eq("Y")
        & prices.price_bdt.gt(0)
        & prices.platform_review_required.eq("N")
    ].copy()

    incidents = frames["incidents"].merge(
        incident_context[[
            "incident_id",
            "reported_platform",
            "registered_platform_id",
            "platform_role",
        ]],
        on="incident_id",
        validate="one_to_one",
    )

    require(
        incidents.platform_id.eq(
            incidents.registered_platform_id
        ).all(),
        "Incident context platform mismatch.",
    )

    incidents["reporting_year"] = pd.to_datetime(
        incidents.reported_on.replace("", pd.NA),
        format="%Y-%m-%d",
        errors="raise",
    ).dt.year.astype("Int64")

    features = frames["platform_features"].merge(
        platforms[[
            "platform_id",
            "platform_name",
        ]],
        on="platform_id",
        validate="many_to_one",
    )

    require(
        features.groupby("platform_id")
        .feature.nunique().eq(12).all(),
        "Incomplete feature matrix.",
    )

    print("Analytical model: PASSED")

    return events, prices, individual, incidents, features


# ======================================================
# 3. DATA QUALITY AND MISSING VALUES
# ======================================================

def analyze_quality(frames, events, prices):
    rows = []

    for name, frame in frames.items():
        for column in frame.columns:
            missing = int(
                frame[column].eq("").sum()
            )

            rows.append({
                "dataset": name,
                "column": column,
                "total_records": len(frame),
                "missing_values": missing,
                "missing_pct": (
                    100 * missing / len(frame)
                    if len(frame)
                    else np.nan
                ),
            })

    save_table(
        pd.DataFrame(rows),
        "missing_value_analysis.csv",
    )

    priced_ids = set(prices.event_id)

    unpriced = events[
        ~events.event_id.isin(priced_ids)
    ].copy()

    save_table(
        unpriced[[
            "event_id",
            "event_name",
            "platform_name",
            "category",
            "city",
            "event_date",
        ]],
        "events_without_prices.csv",
    )

    save_table(
        events[
            events.review_required.eq("Y")
        ][[
            "event_id",
            "event_name",
            "date_review_required",
            "venue_review_required",
            "platform_review_required",
            "duplicate_review_required",
        ]],
        "flagged_event_records.csv",
    )

    source_quality = (
        frames["sources"]
        .groupby(
            ["source_type", "verification_status"],
            dropna=False,
        )
        .size()
        .reset_index(name="source_count")
    )

    save_table(
        source_quality,
        "source_verification_summary.csv",
    )


# ======================================================
# 4. EVENT AND MARKET INTELLIGENCE
# ======================================================

def frequency(frame, column, count_name):
    return (
        frame.groupby(column, dropna=False)
        .size()
        .reset_index(name=count_name)
        .sort_values(
            [count_name, column],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )


def bar_chart(frame, x, y, title, xlabel, filename):
    fig, ax = plt.subplots(figsize=(10, 6))

    plot_data = frame.sort_values(x)

    ax.barh(
        plot_data[y].astype(str),
        plot_data[x],
    )

    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("")

    save_figure(fig, filename)


def analyze_events(events, prices):
    platform_counts = frequency(
        events,
        "platform_name",
        "observed_listings",
    )

    platform_counts["sample_share_pct"] = (
        100 * platform_counts.observed_listings
        / len(events)
    ).round(2)

    save_table(
        platform_counts,
        "event_platform_distribution.csv",
    )

    categories = frequency(
        events,
        "category",
        "observed_listings",
    )

    save_table(
        categories,
        "event_category_distribution.csv",
    )

    cities = frequency(
        events,
        "city",
        "observed_listings",
    )

    save_table(
        cities,
        "event_city_distribution.csv",
    )

    eligible = events[
        events.date_review_required.eq("N")
    ]

    monthly = (
        eligible.groupby("event_month")
        .size()
        .reset_index(name="observed_listings")
        .sort_values("event_month")
    )

    save_table(
        monthly,
        "event_monthly_distribution.csv",
    )

    status = frequency(
        events,
        "event_status",
        "observed_listings",
    )

    save_table(
        status,
        "event_status_distribution.csv",
    )

    coverage = events[
        events.platform_review_required.eq("N")
    ].copy()

    coverage["has_price"] = (
        coverage.event_id.isin(prices.event_id)
    )

    coverage = (
        coverage.groupby("platform_name")
        .agg(
            eligible_event_listings=(
                "event_id", "size"
            ),
            events_with_prices=(
                "has_price", "sum"
            ),
        )
        .reset_index()
    )

    coverage["events_without_prices"] = (
        coverage.eligible_event_listings
        - coverage.events_with_prices
    )

    coverage["pricing_coverage_pct"] = (
        100 * coverage.events_with_prices
        / coverage.eligible_event_listings
    ).round(2)

    save_table(
        coverage,
        "platform_pricing_coverage.csv",
    )

    bar_chart(
        platform_counts,
        "observed_listings",
        "platform_name",
        "Collected Event Listings by Platform",
        "Observed listings",
        "01_event_platform_distribution.png",
    )

    bar_chart(
        categories,
        "observed_listings",
        "category",
        "Collected Event Listings by Category",
        "Observed listings",
        "02_event_category_distribution.png",
    )

    bar_chart(
        cities,
        "observed_listings",
        "city",
        "Geographic Distribution of Collected Listings",
        "Observed listings",
        "03_event_city_distribution.png",
    )

    fig, ax = plt.subplots(figsize=(12, 5))

    ax.bar(
        monthly.event_month,
        monthly.observed_listings,
    )

    ax.tick_params(
        axis="x",
        labelrotation=60,
    )

    ax.set_title(
        "Observed Listings by Published Event Month"
    )

    ax.set_ylabel("Observed listings")

    save_figure(
        fig,
        "04_event_monthly_distribution.png",
    )

    bar_chart(
        coverage,
        "pricing_coverage_pct",
        "platform_name",
        "Pricing Evidence Coverage by Platform",
        "Listings with documented prices (%)",
        "05_platform_pricing_coverage.png",
    )


# ======================================================
# 5. PRICING INTELLIGENCE
# ======================================================

def describe_prices(frame, group_columns):
    return (
        frame.groupby(
            group_columns,
            dropna=False,
        )
        .agg(
            tier_observations=("price_bdt", "size"),
            contributing_events=("event_id", "nunique"),
            minimum_bdt=("price_bdt", "min"),
            q1_bdt=(
                "price_bdt",
                lambda x: x.quantile(0.25),
            ),
            median_bdt=("price_bdt", "median"),
            mean_bdt=("price_bdt", "mean"),
            q3_bdt=(
                "price_bdt",
                lambda x: x.quantile(0.75),
            ),
            maximum_bdt=("price_bdt", "max"),
            std_bdt=("price_bdt", "std"),
        )
        .reset_index()
    )


def analyze_prices(prices, individual):
    summary = describe_prices(
        prices,
        ["price_basis", "offering_kind"],
    )

    summary["iqr_bdt"] = (
        summary.q3_bdt - summary.q1_bdt
    )

    save_table(
        summary.round(2),
        "listed_price_statistics.csv",
    )

    category_prices = describe_prices(
        individual,
        ["category", "price_basis"],
    )

    save_table(
        category_prices.round(2),
        "individual_prices_by_category.csv",
    )

    platform_prices = describe_prices(
        individual,
        ["platform_name", "price_basis"],
    )

    save_table(
        platform_prices.round(2),
        "individual_prices_by_platform.csv",
    )

    offerings = frequency(
        prices,
        "offering_kind",
        "tier_observations",
    )

    save_table(
        offerings,
        "ticket_offering_distribution.csv",
    )

    fees = prices[
        prices.service_fee_bdt.notna()
        & prices.price_basis.eq("Base")
    ].copy()

    save_table(
        fees[[
            "tier_id",
            "event_id",
            "event_name",
            "platform_name",
            "tier_name",
            "price_bdt",
            "service_fee_bdt",
            "price_plus_documented_fee_bdt",
            "service_fee_pct",
        ]].round(2),
        "documented_service_fees.csv",
    )

    fee_summary = (
        fees.groupby("platform_name")
        .agg(
            fee_documented_tiers=(
                "tier_id", "size"
            ),
            contributing_events=(
                "event_id", "nunique"
            ),
            mean_fee_bdt=(
                "service_fee_bdt", "mean"
            ),
            median_fee_bdt=(
                "service_fee_bdt", "median"
            ),
            mean_fee_pct=(
                "service_fee_pct", "mean"
            ),
        )
        .reset_index()
    )

    save_table(
        fee_summary.round(2),
        "service_fee_summary.csv",
    )

    groups = prices[
        prices.offering_kind.eq(
            "Group or Promotional Bundle"
        )
        & prices.group_size.gt(1)
    ].copy()

    save_table(
        groups[[
            "tier_id",
            "event_name",
            "tier_name",
            "price_basis",
            "group_size",
            "price_bdt",
            "listed_price_per_person_bdt",
        ]].round(2),
        "group_ticket_pricing.csv",
    )

    fig, ax = plt.subplots(figsize=(10, 5))

    sns.histplot(
        data=prices,
        x="price_bdt",
        bins="auto",
        ax=ax,
    )

    ax.axvline(
        prices.price_bdt.median(),
        linestyle="--",
        label="Sample median",
    )

    ax.set_title(
        "Listed Price Distribution - Mixed Offering Types"
    )

    ax.set_xlabel("Listed offering price (BDT)")
    ax.legend()

    save_figure(
        fig,
        "06_listed_price_distribution.png",
    )

    bar_chart(
        offerings,
        "tier_observations",
        "offering_kind",
        "Ticket Offering Classification",
        "Observed offerings",
        "07_ticket_offering_distribution.png",
    )

    fig, ax = plt.subplots(figsize=(12, 6))

    if not individual.empty:
        sns.boxplot(
            data=individual,
            x="category",
            y="price_bdt",
            hue="price_basis",
            ax=ax,
        )

        ax.tick_params(
            axis="x",
            labelrotation=30,
        )
    else:
        ax.text(
            0.5,
            0.5,
            "No qualifying observations",
            ha="center",
        )

    ax.set_title(
        "Individual Admission Candidates by Category"
    )

    ax.set_xlabel("Event category")
    ax.set_ylabel("Listed price (BDT)")

    save_figure(
        fig,
        "08_individual_price_boxplot.png",
    )

    fig, ax = plt.subplots(figsize=(9, 6))

    if not fees.empty:
        sns.scatterplot(
            data=fees,
            x="price_bdt",
            y="service_fee_bdt",
            hue="event_name",
            ax=ax,
        )

        ax.legend(
            bbox_to_anchor=(1.02, 1),
            loc="upper left",
        )
    else:
        ax.text(
            0.5,
            0.5,
            "No documented fees",
            ha="center",
        )

    ax.set_title(
        "Documented Service Fees and Base Prices"
    )

    ax.set_xlabel("Base price (BDT)")
    ax.set_ylabel("Documented fee (BDT)")

    save_figure(
        fig,
        "09_service_fee_scatter.png",
    )

    return fees, groups


# ======================================================
# 6. OUTLIER DETECTION AND EXPLORATORY STATISTICS
# ======================================================

def analyze_statistics(prices, individual):
    outlier_rows = []
    statistical_rows = []

    for keys, group in prices.groupby([
        "price_basis",
        "offering_kind",
    ]):
        basis, kind = keys

        values = group.price_bdt.to_numpy(
            dtype=float
        )

        n = len(values)

        q1 = float(
            np.quantile(values, 0.25)
        )

        q3 = float(
            np.quantile(values, 0.75)
        )

        iqr = q3 - q1

        evaluated = n >= 4 and iqr > 0

        lower = (
            q1 - 1.5 * iqr
            if evaluated else np.nan
        )

        upper = (
            q3 + 1.5 * iqr
            if evaluated else np.nan
        )

        skewness = (
            float(stats.skew(
                values,
                bias=False,
            ))
            if n >= 3
            and np.ptp(values) > 0
            else np.nan
        )

        mad = float(
            stats.median_abs_deviation(
                values,
                scale=1,
            )
        )

        statistical_rows.append({
            "price_basis": basis,
            "offering_kind": kind,
            "observations": n,
            "contributing_events":
                group.event_id.nunique(),
            "median_bdt": np.median(values),
            "mean_bdt": np.mean(values),
            "q1_bdt": q1,
            "q3_bdt": q3,
            "iqr_bdt": iqr,
            "median_absolute_deviation_bdt": mad,
            "sample_skewness": skewness,
            "iqr_evaluation": (
                "Evaluated"
                if evaluated
                else "Not evaluated"
            ),
        })

        for row in group.itertuples(
            index=False
        ):
            if not evaluated:
                status = "Not evaluated"
            elif (
                row.price_bdt < lower
                or row.price_bdt > upper
            ):
                status = "Review candidate"
            else:
                status = "Within IQR fences"

            outlier_rows.append({
                "tier_id": row.tier_id,
                "event_name": row.event_name,
                "tier_name": row.tier_name,
                "price_basis": basis,
                "offering_kind": kind,
                "price_bdt": row.price_bdt,
                "group_observations": n,
                "lower_fence_bdt": lower,
                "upper_fence_bdt": upper,
                "outlier_status": status,
            })

    outliers = pd.DataFrame(outlier_rows)

    save_table(
        outliers.round(2),
        "price_outlier_assessments.csv",
    )

    save_table(
        pd.DataFrame(
            statistical_rows
        ).round(4),
        "exploratory_statistical_summary.csv",
    )

    # Event-level summaries reduce repeated-tier weighting.

    event_prices = (
        individual.groupby([
            "event_id",
            "event_name",
            "price_basis",
        ])
        .agg(
            individual_tier_count=(
                "tier_id", "size"
            ),
            median_listed_price_bdt=(
                "price_bdt", "median"
            ),
        )
        .reset_index()
    )

    save_table(
        event_prices,
        "event_level_individual_prices.csv",
    )

    correlations = []

    for basis, group in event_prices.groupby(
        "price_basis"
    ):
        eligible = (
            len(group) >= 5
            and group.individual_tier_count.nunique() > 1
            and group.median_listed_price_bdt.nunique() > 1
        )

        rho = (
            float(stats.spearmanr(
                group.individual_tier_count,
                group.median_listed_price_bdt,
            ).statistic)
            if eligible
            else np.nan
        )

        correlations.append({
            "price_basis": basis,
            "event_observations": len(group),
            "spearman_rho": rho,
            "status": (
                "Exploratory association"
                if eligible
                else "Insufficient variation or observations"
            ),
            "interpretation": (
                "Sample association only; "
                "no population or causal inference"
            ),
        })

    save_table(
        pd.DataFrame(
            correlations,
            columns=[
                "price_basis",
                "event_observations",
                "spearman_rho",
                "status",
                "interpretation",
            ],
        ),
        "exploratory_price_correlations.csv",
    )

    return outliers


# ======================================================
# 7. CUSTOMER TRUST AND INCIDENT ANALYSIS
# ======================================================

def analyze_incidents(incidents):
    issues = frequency(
        incidents,
        "issue_type",
        "incident_records",
    )

    issues["sample_share_pct"] = (
        100 * issues.incident_records
        / len(incidents)
    ).round(2)

    save_table(
        issues,
        "incident_issue_distribution.csv",
    )

    severity = frequency(
        incidents,
        "severity",
        "incident_records",
    )

    save_table(
        severity,
        "incident_severity_distribution.csv",
    )

    verification = frequency(
        incidents,
        "verification_status",
        "incident_records",
    )

    save_table(
        verification,
        "incident_verification_distribution.csv",
    )

    yearly = (
        incidents.groupby(
            "reporting_year",
            dropna=False,
        )
        .size()
        .reset_index(name="incident_records")
    )

    save_table(
        yearly,
        "incident_reporting_year_distribution.csv",
    )

    associations = (
        incidents.groupby([
            "reported_platform",
            "platform_role",
        ])
        .size()
        .reset_index(name="associated_incidents")
    )

    save_table(
        associations,
        "incident_platform_associations.csv",
    )

    bar_chart(
        issues,
        "incident_records",
        "issue_type",
        "Collected Trust Incident Records",
        "Incident records",
        "10_incident_issue_distribution.png",
    )

    bar_chart(
        severity,
        "incident_records",
        "severity",
        "Analyst-Assigned Incident Severity",
        "Incident records",
        "11_incident_severity_distribution.png",
    )


# ======================================================
# 8. COMPETITOR FEATURE ANALYSIS
# ======================================================

def analyze_features(features):
    matrix = features.pivot(
        index="feature",
        columns="platform_name",
        values="available",
    )

    require(
        not matrix.isna().any().any(),
        "Missing platform-feature assessment.",
    )

    save_table(
        matrix.reset_index(),
        "competitor_feature_matrix.csv",
    )

    summary = pd.crosstab(
        features.platform_name,
        features.available,
    ).reindex(
        columns=["Y", "N", "Unknown"],
        fill_value=0,
    )

    summary = summary.rename(columns={
        "Y": "documented_available",
        "N": "documented_unavailable",
        "Unknown": "unknown_features",
    })

    summary["assessed_features"] = (
        summary.sum(axis=1)
    )

    summary["documented_feature_coverage_pct"] = (
        100 * summary.documented_available
        / summary.assessed_features
    ).round(2)

    summary["evidence_completeness_pct"] = (
        100 * (
            summary.documented_available
            + summary.documented_unavailable
        )
        / summary.assessed_features
    ).round(2)

    summary = summary.reset_index()

    save_table(
        summary,
        "competitor_feature_coverage.csv",
    )

    applicability = (
        features.groupby([
            "platform_name",
            "applicability",
            "available",
        ])
        .size()
        .reset_index(name="feature_assessments")
    )

    save_table(
        applicability,
        "feature_applicability_summary.csv",
    )

    fig, ax = plt.subplots(figsize=(11, 8))

    from matplotlib.colors import ListedColormap

    codes = matrix.apply(
        lambda column: column.map({
            "N": 0,
            "Unknown": 1,
            "Y": 2,
        })
    )

    sns.heatmap(
        codes.astype(float),
        annot=matrix.to_numpy(),
        fmt="",
        cmap=ListedColormap([
            "#dc2626",
            "#d1d5db",
            "#16a34a",
        ]),
        vmin=0,
        vmax=2,
        cbar=False,
        linewidths=0.5,
        ax=ax,
    )

    ax.set_title(
        "Documented Competitor Feature Assessment"
    )

    ax.set_xlabel("")
    ax.set_ylabel("")

    ax.tick_params(
        axis="x",
        labelrotation=25,
    )

    save_figure(
        fig,
        "12_competitor_feature_heatmap.png",
    )

    fig, ax = plt.subplots(figsize=(10, 5))

    summary.set_index(
        "platform_name"
    )[[
        "documented_available",
        "documented_unavailable",
        "unknown_features",
    ]].plot(
        kind="barh",
        stacked=True,
        ax=ax,
    )

    ax.set_title(
        "Feature Documentation Completeness"
    )

    ax.set_xlabel("Feature assessments")
    ax.set_ylabel("")

    save_figure(
        fig,
        "13_feature_evidence_coverage.png",
    )


# ======================================================
# 9. SOURCE TRACEABILITY
# ======================================================

def calculate_traceability(frames):
    mappings = {
        "platforms": "platform_id",
        "events": "event_id",
        "ticket_tiers": "tier_id",
        "incidents": "incident_id",
        "reviews": "review_id",
    }

    pieces = []

    for dataset, key in mappings.items():
        frame = frames[dataset][[
            key,
            "source_id",
        ]].copy()

        frame = frame.rename(
            columns={key: "record_id"}
        )

        frame["dataset_name"] = dataset

        pieces.append(frame)

    features = frames["platform_features"]

    feature_records = pd.DataFrame({
        "record_id": (
            features.platform_id
            + "::"
            + features.feature
        ),
        "source_id": features.source_id,
        "dataset_name": "platform_features",
    })

    pieces.append(feature_records)

    records = pd.concat(
        pieces,
        ignore_index=True,
    )

    keys = [
        "dataset_name",
        "record_id",
        "source_id",
    ]

    evidence = (
        frames["evidence"][keys]
        .drop_duplicates()
        .assign(has_field_evidence=True)
    )

    records = records.merge(
        evidence,
        on=keys,
        how="left",
        validate="one_to_one",
    )

    records["source_traceable"] = (
        records.source_id.isin(
            frames["sources"].source_id
        )
        & records.has_field_evidence.eq(True)
    )

    summary = (
        records.groupby("dataset_name")
        .agg(
            total_records=("record_id", "size"),
            traceable_records=(
                "source_traceable", "sum"
            ),
        )
        .reset_index()
    )

    summary["source_traceability_pct"] = (
        100 * summary.traceable_records
        / summary.total_records
    ).round(2)

    save_table(
        summary,
        "source_traceability_summary.csv",
    )

    return float(
        100 * records.source_traceable.mean()
    )


# ======================================================
# 10. PYTHON-TO-SQL KPI RECONCILIATION
# ======================================================

def reconcile_kpis(
    frames,
    events,
    prices,
    features,
    traceability,
):
    total_features = len(features)

    python_values = {
        "KPI-001": len(events),
        "KPI-002": events.platform_id.nunique(),
        "KPI-003": len(prices),
        "KPI-004": prices.price_bdt.median(),
        "KPI-005": prices.price_bdt.mean(),
        "KPI-006": (
            100 * prices.event_id.nunique()
            / len(events)
        ),
        "KPI-007": (
            prices.price_bdt.quantile(0.75)
            - prices.price_bdt.quantile(0.25)
        ),
        "KPI-008": len(frames["incidents"]),
        "KPI-009": (
            100 * features.available.eq("Y").sum()
            / total_features
        ),
        "KPI-010": (
            100 * features.available.isin(
                ["Y", "N"]
            ).sum()
            / total_features
        ),
        "KPI-011": None,
        "KPI-012": None,
        "KPI-013": None,
        "KPI-014": traceability,
    }

    sql_kpis = read_csv(
        SQL / "kpi_scorecard.csv"
    )

    require(
        sql_kpis.kpi_id.is_unique
        and set(sql_kpis.kpi_id)
        == set(python_values),
        "SQL KPI definition mismatch.",
    )

    results = []

    for row in sql_kpis.itertuples(
        index=False
    ):
        value = python_values[row.kpi_id]

        if value is None:
            passed = (
                row.metric_value == ""
                and row.status == "N/A"
            )

            difference = np.nan
        else:
            passed = (
                row.status == "Available"
                and row.metric_value != ""
                and np.isclose(
                    float(row.metric_value),
                    float(value),
                    atol=0.0050001,
                    rtol=0,
                )
            )

            difference = (
                float(value)
                - float(row.metric_value)
            )

        results.append({
            "kpi_id": row.kpi_id,
            "kpi_name": row.kpi_name,
            "sql_value": row.metric_value,
            "python_value": (
                round(float(value), 6)
                if value is not None
                else None
            ),
            "difference": difference,
            "unit": row.unit,
            "metric_status": row.status,
            "reconciliation_status": (
                "PASS" if passed else "FAIL"
            ),
        })

    reconciliation = pd.DataFrame(results)

    save_table(
        reconciliation,
        "python_sql_kpi_reconciliation.csv",
    )

    require(
        reconciliation.reconciliation_status
        .eq("PASS").all(),
        "One or more Python KPIs differ from SQL.",
    )

    print("Python-to-SQL KPI reconciliation: PASSED")

    return reconciliation


# ======================================================
# 11. JUPYTER NOTEBOOK
# ======================================================

def create_notebook():
    def markdown(text):
        return {
            "cell_type": "markdown",
            "metadata": {},
            "source": text.splitlines(
                keepends=True
            ),
        }

    def code(text):
        return {
            "cell_type": "code",
            "metadata": {},
            "execution_count": None,
            "outputs": [],
            "source": text.splitlines(
                keepends=True
            ),
        }

    cells = [
        markdown(
            "# Bangladesh Event Ticketing Intelligence\n"
            "## Exploratory Data Analysis\n\n"
            "Independent portfolio research using "
            "publicly collected event listings, prices, "
            "incidents and feature assessments.\n\n"
            "The sample is non-random and does not "
            "represent the entire Bangladesh market."
        ),
        code(
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "from IPython.display import display, Image\n\n"
            "ROOT = Path.cwd()\n"
            "if not (ROOT / 'data' / 'processed').exists():\n"
            "    ROOT = ROOT.parent\n\n"
            "DATA = ROOT / 'data' / 'processed'\n"
            "RESULTS = ROOT / 'reports' / 'python-analysis'\n"
            "TABLES = RESULTS / 'tables'\n"
            "FIGURES = RESULTS / 'figures'\n\n"
            "events = pd.read_csv(DATA / 'events.csv')\n"
            "prices = pd.read_csv(DATA / 'ticket_tiers.csv')\n"
            "incidents = pd.read_csv(DATA / 'incidents.csv')\n"
            "features = pd.read_csv(DATA / 'platform_features.csv')"
        ),
        markdown(
            "## 1. Dataset Inventory and Quality"
        ),
        code(
            "display(pd.read_csv(TABLES / 'dataset_inventory.csv'))\n"
            "display(pd.read_csv(TABLES / 'flagged_event_records.csv'))"
        ),
        markdown(
            "## 2. Event and Geographic Intelligence\n"
            "Counts describe collected listings, not market share."
        ),
        code(
            "display(pd.read_csv(TABLES / 'event_platform_distribution.csv'))\n"
            "display(Image(filename=str(FIGURES / '01_event_platform_distribution.png')))\n"
            "display(Image(filename=str(FIGURES / '03_event_city_distribution.png')))"
        ),
        markdown(
            "## 3. Ticket Price Analysis\n"
            "Mixed offering prices are descriptive only. "
            "Individual admission candidates are grouped "
            "separately by price basis."
        ),
        code(
            "display(prices['price_bdt'].describe())\n"
            "display(pd.read_csv(TABLES / 'listed_price_statistics.csv'))\n"
            "display(pd.read_csv(TABLES / 'individual_prices_by_category.csv'))\n"
            "display(Image(filename=str(FIGURES / '08_individual_price_boxplot.png')))"
        ),
        markdown(
            "## 4. Service Fees and Group Prices\n"
            "Missing fees are not assumed to be zero."
        ),
        code(
            "display(pd.read_csv(TABLES / 'documented_service_fees.csv'))\n"
            "display(pd.read_csv(TABLES / 'group_ticket_pricing.csv'))\n"
            "display(Image(filename=str(FIGURES / '09_service_fee_scatter.png')))"
        ),
        markdown(
            "## 5. Exploratory Statistical Analysis\n"
            "Outlier flags are review candidates, not errors. "
            "Spearman coefficients describe sample associations."
        ),
        code(
            "display(pd.read_csv(TABLES / 'exploratory_statistical_summary.csv'))\n"
            "display(pd.read_csv(TABLES / 'exploratory_price_correlations.csv'))\n"
            "outliers = pd.read_csv(TABLES / 'price_outlier_assessments.csv')\n"
            "display(outliers['outlier_status'].value_counts())"
        ),
        markdown(
            "## 6. Customer Trust and Reported Incidents\n"
            "Reported incidents are not verified failure rates. "
            "Platform association does not establish liability."
        ),
        code(
            "display(pd.read_csv(TABLES / 'incident_issue_distribution.csv'))\n"
            "display(Image(filename=str(FIGURES / '10_incident_issue_distribution.png')))"
        ),
        markdown(
            "## 7. Competitor Feature Analysis\n"
            "Unknown means insufficient evidence, not absence."
        ),
        code(
            "display(pd.read_csv(TABLES / 'competitor_feature_coverage.csv'))\n"
            "display(Image(filename=str(FIGURES / '12_competitor_feature_heatmap.png')))"
        ),
        markdown(
            "## 8. KPI Reconciliation"
        ),
        code(
            "kpis = pd.read_csv(TABLES / 'python_sql_kpi_reconciliation.csv', keep_default_na=False)\n"
            "display(kpis)\n"
            "assert kpis['reconciliation_status'].eq('PASS').all()"
        ),
        markdown(
            "## 9. Research Limitations\n"
            "- Non-random public data sample.\n"
            "- Incomplete factual source re-verification.\n"
            "- Mixed ticket offering types and fee bases.\n"
            "- Historical listed prices are not transaction values.\n"
            "- No eligible customer app reviews.\n"
            "- No market share, revenue or causal inference."
        ),
    ]

    notebook = {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }

    path = NOTEBOOKS / "01_event_ticketing_eda.ipynb"

    path.write_text(
        json.dumps(
            notebook,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


# ======================================================
# 12. REPORT GENERATION AND MASTER EXECUTION
# ======================================================

def main():
    for directory in [
        OUTPUT,
        TABLES,
        FIGURES,
        NOTEBOOKS,
    ]:
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    frames = load_data()

    (
        events,
        prices,
        individual,
        incidents,
        features,
    ) = build_model(frames)

    analyze_quality(
        frames,
        events,
        prices,
    )

    analyze_events(
        events,
        prices,
    )

    fees, groups = analyze_prices(
        prices,
        individual,
    )

    outliers = analyze_statistics(
        prices,
        individual,
    )

    analyze_incidents(incidents)

    analyze_features(features)

    traceability = calculate_traceability(
        frames
    )

    kpis = reconcile_kpis(
        frames,
        events,
        prices,
        features,
        traceability,
    )

    create_notebook()

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": "PASS",
        "dataset_counts": {
            name: len(frame)
            for name, frame in frames.items()
        },
        "events_with_prices":
            prices.event_id.nunique(),
        "events_without_prices":
            len(events) - prices.event_id.nunique(),
        "pricing_coverage_pct": round(
            100 * prices.event_id.nunique()
            / len(events),
            2,
        ),
        "median_listed_price_bdt": round(
            float(prices.price_bdt.median()),
            2,
        ),
        "mean_listed_price_bdt": round(
            float(prices.price_bdt.mean()),
            2,
        ),
        "listed_price_iqr_bdt": round(
            float(
                prices.price_bdt.quantile(0.75)
                - prices.price_bdt.quantile(0.25)
            ),
            2,
        ),
        "individual_comparison_candidates":
            len(individual),
        "documented_service_fee_records":
            len(fees),
        "group_pricing_records":
            len(groups),
        "outlier_review_candidates": int(
            outliers.outlier_status
            .eq("Review candidate").sum()
        ),
        "outlier_records_removed": 0,
        "feature_status_counts":
            features.available.value_counts().to_dict(),
        "source_traceability_pct": round(
            traceability,
            2,
        ),
        "kpis_reconciled": len(kpis),
        "analysis_tables_generated":
            len(generated_tables),
        "visualizations_generated":
            len(generated_figures),
        "table_files": generated_tables,
        "figure_files": generated_figures,
        "notebook_created": True,
        "notebook_executed": False,
        "source_content_reverified": False,
        "review_analysis_available": False,
        "population_inference_performed": False,
        "database_modified": False,
    }

    (OUTPUT / "phase_05_python_report.json").write_text(
        json.dumps(
            report,
            indent=2,
            default=json_value,
        ),
        encoding="utf-8",
    )

    lines = [
        "# Python Exploratory Analysis Report",
        "",
        "## Research Coverage",
        "",
        f"- Observed event listings: {len(events)}",
        f"- Published ticket offerings: {len(prices)}",
        f"- Reported incidents: {len(incidents)}",
        f"- Feature assessments: {len(features)}",
        f"- Pricing coverage: {report['pricing_coverage_pct']}%",
        "",
        "## Listed Price Statistics",
        "",
        f"- Median: BDT {report['median_listed_price_bdt']:,.2f}",
        f"- Mean: BDT {report['mean_listed_price_bdt']:,.2f}",
        f"- IQR: BDT {report['listed_price_iqr_bdt']:,.2f}",
        "",
        "These values describe mixed published offerings.",
        "They are not transaction prices or revenue estimates.",
        "",
        "## Pricing Evidence",
        "",
        f"- Individual comparison candidates: {len(individual)}",
        f"- Documented service fee records: {len(fees)}",
        f"- Group pricing records: {len(groups)}",
        f"- Outlier review candidates: {report['outlier_review_candidates']}",
        "",
        "No price records were removed as outliers.",
        "",
        "## Validation",
        "",
        f"- SQL KPIs reconciled: {len(kpis)}",
        f"- Source traceability: {traceability:.2f}%",
        "",
        "Traceability is not factual source verification.",
        "",
        "## Research Limitations",
        "",
        "- Non-random sample of public listings and reports.",
        "- Full factual source audit remains incomplete.",
        "- Some ticket offerings have uncertain fee and admission scope.",
        "- Incident association does not establish platform liability.",
        "- No eligible customer review dataset.",
        "- No population-level or causal statistical inference.",
    ]

    (OUTPUT / "exploratory_analysis_report.md").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    print("\nPython and statistical analysis: PASSED")
    print("Events:", len(events))
    print("Ticket tiers:", len(prices))
    print("Incidents:", len(incidents))
    print("Feature assessments:", len(features))
    print("Individual candidates:", len(individual))
    print("Documented fees:", len(fees))
    print(
        "Outlier review candidates:",
        report["outlier_review_candidates"],
    )
    print("KPI reconciliations:", len(kpis))
    print(
        "Analysis tables:",
        len(generated_tables),
    )
    print(
        "Visualizations:",
        len(generated_figures),
    )
    print("Notebook created: True")
    print("Phase 05 execution: PASSED")


if __name__ == "__main__":
    main()
