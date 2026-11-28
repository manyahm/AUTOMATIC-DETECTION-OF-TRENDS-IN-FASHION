"""Collect and validate image files, then record their metadata in posts.csv."""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd
from PIL import Image, UnidentifiedImageError


PROJECT_ROOT = Path(__file__).resolve().parent.parent
IMAGE_FOLDER = PROJECT_ROOT / "dataset" / "images"
POSTS_FILE = PROJECT_ROOT / "dataset" / "posts.csv"
METADATA_FILE = PROJECT_ROOT / "dataset" / "metadata.csv"
CSV_COLUMNS = [
    "post_id",
    "image_name",
    "image_path",
    "caption",
    "date",
    "status",
]
DEFAULT_CAPTION = "No caption available"


def _read_existing_posts():
    """Load existing posts and translate the scaffold's older CSV headers."""
    if not POSTS_FILE.exists():
        return pd.DataFrame(columns=CSV_COLUMNS)

    try:
        posts = pd.read_csv(POSTS_FILE)
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=CSV_COLUMNS)

    # Keep existing rows while supporting the original starter CSV format.
    legacy_columns = {
        "text": "caption",
        "timestamp": "date",
    }
    for old_name, new_name in legacy_columns.items():
        if new_name not in posts.columns and old_name in posts.columns:
            posts[new_name] = posts[old_name]

    if "image_name" not in posts.columns:
        if "image_path" in posts.columns:
            posts["image_name"] = posts["image_path"].map(
                lambda value: Path(str(value)).name if pd.notna(value) else ""
            )
        else:
            posts["image_name"] = ""

    defaults = {
        "post_id": "",
        "image_path": "",
        "caption": DEFAULT_CAPTION,
        "date": "",
        "status": "Pending",
    }
    for column, default in defaults.items():
        if column not in posts.columns:
            posts[column] = default

    posts["post_id"] = posts["post_id"].apply(
        lambda value: str(uuid4())
        if pd.isna(value) or not str(value).strip()
        else value
    )

    posts["status"] = posts["status"].fillna("Pending")
    extra_columns = [column for column in posts.columns if column not in CSV_COLUMNS]
    return posts[CSV_COLUMNS + extra_columns]


def _read_metadata():
    """Read optional dataset/metadata.csv rows keyed by image_name.

    The optional file should have image_name, caption, and date columns.
    """
    if not METADATA_FILE.exists():
        return {}

    metadata = pd.read_csv(METADATA_FILE)
    if "image_name" not in metadata.columns:
        return {}

    records = {}
    for _, row in metadata.iterrows():
        image_name = row["image_name"]
        if pd.isna(image_name):
            continue
        records[str(image_name).strip().lower()] = row
    return records


def collect_images():
    """Validate images and add new image records to dataset/posts.csv."""
    POSTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    posts = _read_existing_posts()
    existing_names = {
        str(value).strip().lower()
        for value in posts["image_name"].dropna()
    }
    existing_paths = {
        str(value).replace("\\", "/").strip().lower()
        for value in posts["image_path"].dropna()
    }
    metadata = _read_metadata()

    images_found = 0
    valid_images = 0
    invalid_images = 0
    added_images = []

    if IMAGE_FOLDER.exists():
        for image_path in sorted(IMAGE_FOLDER.rglob("*")):
            if not image_path.is_file() or image_path.suffix.lower() not in {
                ".jpg",
                ".jpeg",
                ".png",
                ".webp",
            }:
                continue

            images_found += 1
            try:
                with Image.open(image_path) as image:
                    image.verify()
            except (UnidentifiedImageError, OSError, ValueError):
                invalid_images += 1
                continue

            valid_images += 1
            image_name = image_path.name
            relative_path = image_path.relative_to(PROJECT_ROOT).as_posix()
            if (
                image_name.lower() in existing_names
                or relative_path.lower() in existing_paths
            ):
                continue

            image_metadata = metadata.get(image_name.lower())
            caption = DEFAULT_CAPTION
            date = datetime.fromtimestamp(image_path.stat().st_mtime).date().isoformat()
            if image_metadata is not None:
                if "caption" in image_metadata and pd.notna(image_metadata["caption"]):
                    caption = str(image_metadata["caption"]).strip() or DEFAULT_CAPTION
                if "date" in image_metadata and pd.notna(image_metadata["date"]):
                    date = str(image_metadata["date"]).strip() or date

            added_images.append(
                {
                    "post_id": str(uuid4()),
                    "image_name": image_name,
                    "image_path": relative_path,
                    "caption": caption,
                    "date": date,
                    "status": "Pending",
                }
            )
            existing_names.add(image_name.lower())
            existing_paths.add(relative_path.lower())
    else:
        print(f"Image folder not found: {IMAGE_FOLDER.relative_to(PROJECT_ROOT)}")

    if added_images:
        posts = pd.concat([posts, pd.DataFrame(added_images)], ignore_index=True)

    posts.to_csv(POSTS_FILE, index=False)
    print(f"Total images collected: {len(added_images)}")
    print(f"Valid images: {valid_images}")
    print(f"Invalid images: {invalid_images}")

    return {
        "images_found": images_found,
        "valid_images": valid_images,
        "invalid_images": invalid_images,
        "collected": len(added_images),
    }


if __name__ == "__main__":
    collect_images()
