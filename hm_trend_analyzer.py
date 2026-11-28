"""Compare weekly H&M transaction counts for products, groups, and colours."""

import sys
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = PROJECT_ROOT / "outputs" / "hm_weekly_trends.csv"
OUTPUT_FILES = {
    "product_group_name": PROJECT_ROOT / "outputs" / "hm_trend_analysis_product_groups.csv",
    "product_type_name": PROJECT_ROOT / "outputs" / "hm_trend_analysis_product_types.csv",
    "colour_group_name": PROJECT_ROOT / "outputs" / "hm_trend_analysis_colours.csv",
}
REQUIRED_COLUMNS = {
    "week_start",
    "product_type_name",
    "product_group_name",
    "colour_group_name",
    "transaction_count",
}
STABLE_THRESHOLD_PERCENT = 5.0
DATASET_END_DATE = pd.Timestamp("2020-09-22")


def load_weekly_data(file_path):
    """Load the weekly CSV and discard rows with unusable dates or counts."""
    data = pd.read_csv(file_path)
    missing_columns = REQUIRED_COLUMNS - set(data.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"CSV is missing required column(s): {missing}")
    if data.empty:
        raise ValueError("The weekly CSV contains no transaction rows.")

    data = data.copy()
    data["week_start"] = pd.to_datetime(data["week_start"], errors="coerce")
    data["transaction_count"] = pd.to_numeric(
        data["transaction_count"], errors="coerce"
    )

    invalid_dates = int(data["week_start"].isna().sum())
    invalid_counts = int(data["transaction_count"].isna().sum())
    data = data.dropna(subset=["week_start", "transaction_count"])
    if data.empty:
        raise ValueError("No rows have both a valid week_start and transaction_count.")

    # Keep records with missing labels visible instead of silently dropping them.
    for column in OUTPUT_FILES:
        data[column] = data[column].fillna("Unknown").astype(str).str.strip()
        data.loc[data[column] == "", column] = "Unknown"

    return data, invalid_dates, invalid_counts


def classify_change(latest_count, previous_count):
    """Return absolute/percentage change and a trend label for one attribute."""
    absolute_change = latest_count - previous_count

    if previous_count == 0:
        if latest_count == 0:
            return absolute_change, 0.0, "Stable"
        # A percentage change from zero is undefined, but the count is rising.
        return absolute_change, None, "Rising"

    percentage_change = absolute_change / previous_count * 100
    if percentage_change > STABLE_THRESHOLD_PERCENT:
        trend = "Rising"
    elif percentage_change < -STABLE_THRESHOLD_PERCENT:
        trend = "Falling"
    else:
        trend = "Stable"

    return absolute_change, percentage_change, trend


def analyze_attribute(data, attribute_column, latest_week, previous_week):
    """Aggregate one attribute by week and compare the latest two available weeks."""
    weekly_counts = (
        data.groupby(["week_start", attribute_column], as_index=False)[
            "transaction_count"
        ]
        .sum()
    )
    latest_rows = weekly_counts[weekly_counts["week_start"] == latest_week]
    latest_counts = dict(
        zip(latest_rows[attribute_column], latest_rows["transaction_count"])
    )
    latest_maximum = latest_rows["transaction_count"].max()
    most_frequent = set(
        latest_rows.loc[
            latest_rows["transaction_count"] == latest_maximum, attribute_column
        ]
    )

    if previous_week is None:
        previous_counts = {}
    else:
        previous_rows = weekly_counts[weekly_counts["week_start"] == previous_week]
        previous_counts = dict(
            zip(previous_rows[attribute_column], previous_rows["transaction_count"])
        )

    results = []
    for attribute in sorted(set(latest_counts) | set(previous_counts)):
        latest_count = latest_counts.get(attribute, 0)
        previous_count = previous_counts.get(attribute)

        if previous_week is None:
            absolute_change = None
            percentage_change = None
            trend = "Insufficient data"
        else:
            previous_count = previous_count if previous_count is not None else 0
            absolute_change, percentage_change, trend = classify_change(
                latest_count, previous_count
            )

        results.append(
            {
                attribute_column: attribute,
                "latest_week": latest_week.date().isoformat(),
                "previous_week": (
                    previous_week.date().isoformat() if previous_week is not None else ""
                ),
                "latest_count": latest_count,
                "previous_count": previous_count,
                "absolute_change": absolute_change,
                "percentage_change": percentage_change,
                "trend": trend,
                "is_most_frequent_latest_week": attribute in most_frequent,
            }
        )

    return pd.DataFrame(results)


def save_reports(data, latest_week, previous_week):
    """Create one trend report for product groups, types, and colours."""
    reports = {}
    for attribute_column, output_file in OUTPUT_FILES.items():
        report = analyze_attribute(
            data, attribute_column, latest_week, previous_week
        )
        report.to_csv(output_file, index=False, na_rep="")
        reports[attribute_column] = report
    return reports


def print_attribute_summary(attribute_column, report):
    """Print trend totals and the most frequent attributes for one dimension."""
    print(f"\n{attribute_column.replace('_', ' ').title()}:")

    most_frequent = report[report["is_most_frequent_latest_week"]]
    if most_frequent.empty:
        print("  Most frequent in latest week: none")
    else:
        details = [
            f"{row[attribute_column]} ({row['latest_count']:,.0f})"
            for _, row in most_frequent.iterrows()
        ]
        print("  Most frequent in latest week: " + ", ".join(details))

    for trend in ("Rising", "Falling", "Stable", "Insufficient data"):
        matching = report[report["trend"] == trend]
        if matching.empty:
            continue
        print(f"  {trend}: {len(matching)}")
        if trend in {"Rising", "Falling"}:
            for _, row in matching.iterrows():
                percentage = row["percentage_change"]
                if pd.isna(percentage):
                    change_text = "percentage change undefined (previous count was 0)"
                else:
                    change_text = f"{percentage:+.1f}%"
                print(
                    f"    {row[attribute_column]}: "
                    f"{row['absolute_change']:+,.0f} ({change_text})"
                )


def main():
    """Run the H&M weekly trend analysis and report its results."""
    try:
        data, invalid_dates, invalid_counts = load_weekly_data(INPUT_FILE)
        final_week_start = DATASET_END_DATE - pd.Timedelta(
            days=DATASET_END_DATE.weekday()
        )
        # The dataset ends on Tuesday, so its Monday-starting final week is partial.
        complete_data = data[data["week_start"] < final_week_start].copy()
        if complete_data.empty:
            raise ValueError("No complete weeks remain after excluding the final partial week.")

        available_weeks = sorted(complete_data["week_start"].drop_duplicates())
        latest_week = available_weeks[-1]
        previous_week = available_weeks[-2] if len(available_weeks) > 1 else None
        reports = save_reports(complete_data, latest_week, previous_week)
    except FileNotFoundError:
        print(f"Error: Input CSV was not found: {INPUT_FILE}", file=sys.stderr)
        return 1
    except PermissionError as error:
        print(f"Error: Permission denied: {error}", file=sys.stderr)
        return 1
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError, ValueError) as error:
        print(f"Error: Could not analyze the weekly CSV: {error}", file=sys.stderr)
        return 1

    print("H&M weekly fashion trend analysis")
    print(f"Rows with invalid dates skipped: {invalid_dates:,}")
    print(f"Rows with invalid transaction counts skipped: {invalid_counts:,}")
    print(f"Maximum transaction date used for completeness: {DATASET_END_DATE.date().isoformat()}")
    print(
        f"Excluded incomplete final week beginning {final_week_start.date().isoformat()} "
        "from trend comparisons."
    )
    print(f"Latest complete week: {latest_week.date().isoformat()}")
    print(
        "Previous complete week: "
        + (previous_week.date().isoformat() if previous_week is not None else "Not available")
    )
    if previous_week is None:
        print("Trend direction needs at least two available weeks.")
    else:
        print(f"Stable threshold: within +/-{STABLE_THRESHOLD_PERCENT:.0f}%")

    for attribute_column, report in reports.items():
        print_attribute_summary(attribute_column, report)
        print(f"  Saved: {OUTPUT_FILES[attribute_column]}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
