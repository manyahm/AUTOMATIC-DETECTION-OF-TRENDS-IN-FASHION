"""Analyze weekly fashion attribute counts and summarize trend direction."""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FOLDER = PROJECT_ROOT / "outputs"

# These are the weekly reports created by modules/trend_counter.py.
WEEKLY_REPORTS = {
    "clothing_item": "weekly_clothing_counts.csv",
    "colour": "weekly_colour_counts.csv",
    "fashion_style": "weekly_style_counts.csv",
}

ANALYSIS_COLUMNS = [
    "attribute",
    "latest_week",
    "latest_count",
    "previous_week",
    "previous_count",
    "change",
    "trend",
    "most_frequent_latest_week",
]

# Changes within 5% of the previous count are treated as stable.
STABLE_CHANGE_THRESHOLD = 0.05


def load_weekly_report(report_path):
    """Read one Module 5 report, returning an empty table if it is missing."""
    report_path = Path(report_path)
    if not report_path.exists():
        print(f"Weekly report not found: {report_path}")
        return pd.DataFrame(columns=["week_start", "attribute", "count"])

    try:
        report = pd.read_csv(report_path)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        print(f"Could not read weekly report {report_path}: {error}")
        return pd.DataFrame(columns=["week_start", "attribute", "count"])

    required_columns = {"week_start", "attribute", "count"}
    if not required_columns.issubset(report.columns):
        missing = sorted(required_columns - set(report.columns))
        print(f"Weekly report {report_path} is missing columns: {', '.join(missing)}")
        return pd.DataFrame(columns=["week_start", "attribute", "count"])

    return report[["week_start", "attribute", "count"]].copy()


def analyze_weekly_report(report, stable_threshold=STABLE_CHANGE_THRESHOLD):
    """Analyze the latest week per attribute and flag the latest-week leaders.

    Trend direction is based on the newest two weeks in this report. Categories
    absent from one of those weeks count as zero. With only one distinct week,
    trend direction is reported as insufficient historical data.
    """
    if report.empty:
        return pd.DataFrame(columns=ANALYSIS_COLUMNS)

    weekly = report.copy()
    weekly["week_start"] = pd.to_datetime(weekly["week_start"], errors="coerce")
    weekly["count"] = pd.to_numeric(weekly["count"], errors="coerce").fillna(0)
    weekly["attribute"] = weekly["attribute"].astype("string").str.strip().str.casefold()
    weekly = weekly.dropna(subset=["week_start", "attribute"])
    weekly = weekly[weekly["attribute"] != ""]

    if weekly.empty:
        return pd.DataFrame(columns=ANALYSIS_COLUMNS)

    # Combine duplicate attribute/week rows safely before comparing weeks.
    weekly = (
        weekly.groupby(["week_start", "attribute"], as_index=False)["count"]
        .sum()
        .sort_values(["week_start", "attribute"])
    )
    weeks = sorted(weekly["week_start"].unique())
    latest_week = pd.Timestamp(weeks[-1])
    previous_week = pd.Timestamp(weeks[-2]) if len(weeks) > 1 else None
    latest_counts = weekly.loc[weekly["week_start"] == latest_week].set_index("attribute")["count"]

    # Mark every attribute tied for the largest count in the latest week.
    top_count = latest_counts.max()
    top_attributes = set(latest_counts[latest_counts == top_count].index) if top_count > 0 else set()

    rows = []
    for attribute in sorted(weekly["attribute"].unique()):
        latest_count = float(latest_counts.get(attribute, 0))

        if previous_week is None:
            previous_count = pd.NA
            change = pd.NA
            trend = "Insufficient historical data"
        else:
            previous_week_counts = weekly.loc[
                weekly["week_start"] == previous_week
            ].set_index("attribute")["count"]
            previous_count = float(previous_week_counts.get(attribute, 0))
            change = latest_count - previous_count

            if previous_count == 0:
                trend = "Stable" if latest_count == 0 else "Rising"
            else:
                relative_change = change / previous_count
                if abs(relative_change) <= stable_threshold:
                    trend = "Stable"
                elif change > 0:
                    trend = "Rising"
                elif change < 0:
                    trend = "Falling"
                else:
                    trend = "Stable"

        rows.append(
            {
                "attribute": attribute,
                "latest_week": latest_week.strftime("%Y-%m-%d"),
                "latest_count": latest_count,
                "previous_week": (
                    previous_week.strftime("%Y-%m-%d")
                    if previous_week is not None
                    else pd.NA
                ),
                "previous_count": previous_count,
                "change": change,
                "trend": trend,
                "most_frequent_latest_week": attribute in top_attributes,
            }
        )

    return pd.DataFrame(rows, columns=ANALYSIS_COLUMNS)


def analyze_all_reports(output_folder=OUTPUT_FOLDER):
    """Analyze each Module 5 CSV and save a separate trend analysis report."""
    output_folder = Path(output_folder)
    analysis_reports = {}

    for attribute_type, weekly_filename in WEEKLY_REPORTS.items():
        weekly_path = output_folder / weekly_filename
        weekly_report = load_weekly_report(weekly_path)
        analysis = analyze_weekly_report(weekly_report)
        analysis_reports[attribute_type] = analysis

        if analysis.empty:
            print(f"No usable weekly data for {attribute_type}.")
        elif analysis["trend"].eq("Insufficient historical data").all():
            print(
                f"Insufficient historical data for {attribute_type}: "
                "only one week is available; trend directions were not assigned."
            )

        if not analysis.empty:
            leaders = analysis.loc[
                analysis["most_frequent_latest_week"], ["attribute", "latest_count"]
            ]
            if not leaders.empty:
                leader_text = ", ".join(
                    f"{row.attribute} ({row.latest_count:g})"
                    for row in leaders.itertuples(index=False)
                )
                print(f"Most frequent {attribute_type} in latest week: {leader_text}")

        output_path = output_folder / f"trend_analysis_{attribute_type}.csv"
        output_folder.mkdir(parents=True, exist_ok=True)
        analysis.to_csv(output_path, index=False)
        print(f"Saved {attribute_type} analysis: {output_path}")

    return analysis_reports


if __name__ == "__main__":
    analyze_all_reports()
