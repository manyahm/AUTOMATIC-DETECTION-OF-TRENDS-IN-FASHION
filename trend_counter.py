"""Count clothing items, colours, and styles for each calendar week."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd


# Build paths from this file so the script can run from any working directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_FILE = PROJECT_ROOT / "database" / "fashion_trends.db"
OUTPUT_FOLDER = PROJECT_ROOT / "outputs"

ATTRIBUTE_COLUMNS = {
    "clothing_item": "weekly_clothing_counts.csv",
    "colour": "weekly_colour_counts.csv",
    "fashion_style": "weekly_style_counts.csv",
}
COUNT_COLUMNS = ["week_start", "attribute", "count"]


def get_fashion_records(database_path=DATABASE_FILE):
    """Read Fashion records from SQLite without changing the database.

    Returns a DataFrame, including an empty one when the table has no records.
    Returns None and prints an explanation if the database/table cannot be read.
    """
    database_path = Path(database_path)
    if not database_path.exists():
        print(f"Database not found: {database_path}")
        return None

    query = """
    SELECT date, clothing_item, colour, fashion_style
    FROM fashion_posts
    WHERE LOWER(TRIM(COALESCE(status, ''))) = 'fashion'
    """
    try:
        with closing(sqlite3.connect(database_path)) as connection:
            return pd.read_sql_query(query, connection)
    except (OSError, sqlite3.Error, pd.errors.DatabaseError) as error:
        print(f"Could not read Fashion records from the database: {error}")
        return None


def count_weekly_attributes(records):
    """Return weekly count tables and the number of weeks with valid dates.

    Calendar weeks start on Monday. Rows with missing or invalid dates are
    excluded from the weekly counts; missing attribute values are excluded from
    that attribute's count only.
    """
    empty_reports = {
        column: pd.DataFrame(columns=COUNT_COLUMNS)
        for column in ATTRIBUTE_COLUMNS
    }
    if records.empty or "date" not in records.columns:
        return empty_reports, 0

    dated_records = records.copy()
    parsed_dates = pd.to_datetime(dated_records["date"], errors="coerce")
    valid_date_mask = parsed_dates.notna()
    dated_records = dated_records.loc[valid_date_mask].copy()

    if dated_records.empty:
        return empty_reports, 0

    # Subtract the weekday offset to group each date under its Monday.
    dated_records["week_start"] = (
        parsed_dates.loc[valid_date_mask]
        .dt.normalize()
        .sub(pd.to_timedelta(parsed_dates.loc[valid_date_mask].dt.weekday, unit="D"))
        .dt.strftime("%Y-%m-%d")
        .values
    )
    week_count = dated_records["week_start"].nunique()
    reports = {}

    for column in ATTRIBUTE_COLUMNS:
        if column not in dated_records.columns:
            reports[column] = pd.DataFrame(columns=COUNT_COLUMNS)
            continue

        # Ignore blank/missing labels and trim spaces so equivalent labels count
        # together. The saved attribute value is the normalized label.
        values = dated_records[column].astype("string").str.strip()
        valid_attribute_mask = values.notna() & values.ne("")
        attribute_records = dated_records.loc[valid_attribute_mask, ["week_start"]].copy()
        attribute_records["attribute"] = values.loc[valid_attribute_mask].str.casefold()

        counts = (
            attribute_records.groupby(["week_start", "attribute"])
            .size()
            .reset_index(name="count")
            .sort_values(["week_start", "attribute"])
            .reset_index(drop=True)
        )
        reports[column] = counts[COUNT_COLUMNS]

    return reports, week_count


def save_weekly_counts(reports, output_folder=OUTPUT_FOLDER):
    """Save one CSV report for each attribute and return their file paths."""
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    saved_files = {}
    for column, filename in ATTRIBUTE_COLUMNS.items():
        report = reports.get(column, pd.DataFrame(columns=COUNT_COLUMNS))
        file_path = output_folder / filename
        report[COUNT_COLUMNS].to_csv(file_path, index=False)
        saved_files[column] = file_path
        print(f"Saved {column} counts: {file_path}")

    return saved_files


def generate_weekly_trends(database_path=DATABASE_FILE, output_folder=OUTPUT_FOLDER):
    """Load Fashion rows, count attributes by week, and write CSV reports."""
    records = get_fashion_records(database_path)
    if records is None:
        return None

    if records.empty:
        print("No Fashion records found in the database.")

    reports, week_count = count_weekly_attributes(records)
    if week_count == 0:
        print("No valid dates found; weekly trend counts will be empty.")
    elif week_count == 1:
        print(
            "Warning: the database contains Fashion records for only one "
            "calendar week. Multiple weeks are required to identify trend direction."
        )

    saved_files = save_weekly_counts(reports, output_folder)
    print(
        f"Weekly counting complete: {len(records)} Fashion records, "
        f"{week_count} calendar week(s)."
    )
    return {
        "reports": reports,
        "saved_files": saved_files,
        "record_count": len(records),
        "week_count": week_count,
    }


if __name__ == "__main__":
    generate_weekly_trends()
