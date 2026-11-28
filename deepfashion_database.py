
"""Import verified DeepFashion metadata into a separate SQLite table."""

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = PROJECT_ROOT / "outputs" / "deepfashion_metadata.csv"
DATABASE_FILE = PROJECT_ROOT / "database" / "fashion_trends.db"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS deepfashion_images (
    image_filename TEXT PRIMARY KEY,
    category_id INTEGER,
    category_name TEXT,
    partition TEXT,
    positive_attribute_count INTEGER,
    positive_attributes TEXT
)
"""


def import_deepfashion_metadata():
    if not CSV_FILE.exists():
        print(f"Metadata file not found: {CSV_FILE}")
        return

    try:
        metadata = pd.read_csv(CSV_FILE)
        required = [
            "image_filename",
            "category_id",
            "category_name",
            "partition",
            "positive_attribute_count",
            "positive_attributes",
        ]

        if not all(column in metadata.columns for column in required):
            print("Metadata CSV is missing required columns.")
            return

        if metadata["image_filename"].isna().any():
            print("Missing image filenames found. Import cancelled.")
            return

        if metadata["image_filename"].duplicated().any():
            print("Duplicate image paths found. Import cancelled.")
            return

        DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(DATABASE_FILE) as connection:
            connection.execute(CREATE_TABLE_SQL)

            metadata[required].to_sql(
                "deepfashion_images",
                connection,
                if_exists="append",
                index=False,
            )

            count = connection.execute(
                "SELECT COUNT(*) FROM deepfashion_images"
            ).fetchone()[0]

        print(f"DeepFashion import complete. Records in table: {count}")

    except (OSError, sqlite3.Error, pd.errors.ParserError, ValueError) as error:
        print(f"DeepFashion import failed: {error}")


if __name__ == "__main__":
    import_deepfashion_metadata()

