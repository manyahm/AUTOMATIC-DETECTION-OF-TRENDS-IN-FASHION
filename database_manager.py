"""Create and synchronize the SQLite database from dataset/posts.csv."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd


# Resolve paths from this module so commands work from any current directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = PROJECT_ROOT / "dataset" / "posts.csv"
DATABASE_FILE = PROJECT_ROOT / "database" / "fashion_trends.db"

# Keep this list aligned with the columns stored by the database module.
POST_COLUMNS = [
    "post_id",
    "image_name",
    "image_path",
    "caption",
    "date",
    "status",
    "confidence",
    "clothing_item",
    "colour",
    "fashion_style",
]

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS fashion_posts (
    post_id TEXT PRIMARY KEY,
    image_name TEXT,
    image_path TEXT,
    caption TEXT,
    date TEXT,
    status TEXT,
    confidence REAL,
    clothing_item TEXT,
    colour TEXT,
    fashion_style TEXT
)
"""


def create_database():
    """Create the database folder and fashion_posts table if they do not exist."""
    try:
        DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(DATABASE_FILE)) as connection:
            with connection:
                connection.execute(CREATE_TABLE_SQL)
        print(f"Database ready: {DATABASE_FILE.relative_to(PROJECT_ROOT)}")
        return True
    except (OSError, sqlite3.Error) as error:
        print(f"Could not create database: {error}")
        return False


def _to_database_value(value, column):
    """Convert Pandas values to SQLite-safe values, using None for missing data."""
    if pd.isna(value):
        return None

    if column == "confidence":
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    return str(value)


def import_csv_to_database():
    """Insert new CSV posts and update stored posts whose values have changed.

    Returns a dictionary containing inserted, updated, unchanged, skipped,
    and total record counts. The source CSV is only read and is never modified.
    """
    if not CSV_FILE.exists():
        print(f"CSV file not found: {CSV_FILE.relative_to(PROJECT_ROOT)}")
        return None

    if not create_database():
        return None

    try:
        posts = pd.read_csv(CSV_FILE)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        print(f"Could not read posts CSV: {error}")
        return None

    if "post_id" not in posts.columns:
        print("Cannot import posts: posts.csv has no post_id column.")
        return None

    # Older or partial CSVs may not yet contain all optional attribute columns.
    for column in POST_COLUMNS:
        if column not in posts.columns:
            posts[column] = pd.NA

    insert_sql = """
    INSERT INTO fashion_posts (
        post_id, image_name, image_path, caption, date, status, confidence,
        clothing_item, colour, fashion_style
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    update_sql = """
    UPDATE fashion_posts
    SET image_name = ?, image_path = ?, caption = ?, date = ?, status = ?,
        confidence = ?, clothing_item = ?, colour = ?, fashion_style = ?
    WHERE post_id = ?
    """
    select_sql = """
    SELECT image_name, image_path, caption, date, status, confidence,
           clothing_item, colour, fashion_style
    FROM fashion_posts
    WHERE post_id = ?
    """

    imported = 0
    updated = 0
    unchanged = 0
    skipped = 0

    try:
        with closing(sqlite3.connect(DATABASE_FILE)) as connection:
            with connection:
                for _, row in posts.iterrows():
                    post_id = _to_database_value(row["post_id"], "post_id")
                    if post_id is None or not post_id.strip():
                        print("Skipping CSV row with a missing post_id.")
                        skipped += 1
                        continue

                    values = [
                        _to_database_value(row[column], column)
                        for column in POST_COLUMNS
                    ]
                    current = connection.execute(select_sql, (post_id,)).fetchone()

                    if current is None:
                        connection.execute(insert_sql, values)
                        imported += 1
                    else:
                        # SQLite values are compared in column order, including NULL.
                        new_values = tuple(values[1:])
                        if tuple(current) == new_values:
                            unchanged += 1
                        else:
                            connection.execute(update_sql, values[1:] + [post_id])
                            updated += 1

                total = connection.execute(
                    "SELECT COUNT(*) FROM fashion_posts"
                ).fetchone()[0]

        result = {
            "imported": imported,
            "updated": updated,
            "unchanged": unchanged,
            "skipped": skipped,
            "total": total,
        }
        print(
            "Import complete: "
            f"{imported} imported, {updated} updated, "
            f"{unchanged} unchanged, {skipped} skipped."
        )
        print(f"Total records stored: {total}")
        return result
    except (OSError, sqlite3.Error) as error:
        print(f"Could not import CSV records into the database: {error}")
        return None


def get_all_posts():
    """Return all database posts as a list of dictionaries."""
    if not create_database():
        return None

    try:
        with closing(sqlite3.connect(DATABASE_FILE)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT * FROM fashion_posts ORDER BY post_id"
            ).fetchall()
        return [dict(row) for row in rows]
    except (OSError, sqlite3.Error) as error:
        print(f"Could not retrieve posts from the database: {error}")
        return None


def get_database_summary():
    """Return total post count and counts grouped by status."""
    if not create_database():
        return None

    try:
        with closing(sqlite3.connect(DATABASE_FILE)) as connection:
            total = connection.execute(
                "SELECT COUNT(*) FROM fashion_posts"
            ).fetchone()[0]
            status_rows = connection.execute(
                """
                SELECT COALESCE(status, 'Missing') AS status, COUNT(*) AS count
                FROM fashion_posts
                GROUP BY COALESCE(status, 'Missing')
                ORDER BY COALESCE(status, 'Missing')
                """
            ).fetchall()

        summary = {
            "total_records": total,
            "records_by_status": {status: count for status, count in status_rows},
        }
        print(f"Total records: {total}")
        for status, count in summary["records_by_status"].items():
            print(f"{status}: {count}")
        return summary
    except (OSError, sqlite3.Error) as error:
        print(f"Could not summarize the database: {error}")
        return None


if __name__ == "__main__":
    import_csv_to_database()