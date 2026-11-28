"""Detect basic clothing attributes in Fashion images using Hugging Face CLIP."""

from pathlib import Path

import pandas as pd
from PIL import Image, UnidentifiedImageError


PROJECT_ROOT = Path(__file__).resolve().parent.parent
POSTS_FILE = PROJECT_ROOT / "dataset" / "posts.csv"
MODEL_NAME = "openai/clip-vit-base-patch16"

# Pair descriptive CLIP prompts with short values for the output CSV.
CLOTHING_CANDIDATES = {
    "shirts": "A photograph of a person wearing a shirt.",
    "t-shirts": "A photograph of a person wearing a t-shirt.",
    "jeans": "A photograph of a person wearing jeans.",
    "trousers": "A photograph of a person wearing trousers.",
    "dresses": "A photograph of a person wearing a dress.",
    "skirts": "A photograph of a person wearing a skirt.",
    "jackets": "A photograph of a person wearing a jacket.",
    "coats": "A photograph of a person wearing a coat.",
    "shoes": "A photograph focused on a pair of shoes.",
    "bags": "A photograph focused on a fashion bag.",
    "accessories": "A photograph focused on fashion accessories.",
}

COLOUR_CANDIDATES = {
    colour: f"The dominant clothing colour in the image is {colour}."
    for colour in (
        "black",
        "white",
        "red",
        "blue",
        "green",
        "yellow",
        "pink",
        "brown",
        "grey",
        "purple",
    )
}

STYLE_CANDIDATES = {
    style: f"The outfit shown in the image has a {style} fashion style."
    for style in ("casual", "formal", "streetwear", "vintage", "sporty", "traditional")
}

ATTRIBUTE_COLUMNS = ["clothing_item", "colour", "fashion_style"]


def _load_classifier():
    """Load the CLIP zero-shot image-classification pipeline."""
    from transformers import pipeline

    return pipeline(
        task="zero-shot-image-classification",
        model=MODEL_NAME,
    )


def _best_matching_attribute(classifier, image, candidates):
    """Return the candidate with the highest CLIP similarity score.

    CLIP scores indicate relative similarity among the supplied descriptions;
    they are not calibrated probabilities.
    """
    prompts = list(candidates.values())
    results = classifier(image, candidate_labels=prompts)
    if not results:
        raise ValueError("CLIP returned no candidate scores.")

    best_prompt = max(results, key=lambda result: float(result["score"]))["label"]
    prompt_to_attribute = {prompt: attribute for attribute, prompt in candidates.items()}
    if best_prompt not in prompt_to_attribute:
        raise ValueError(f"CLIP returned an unexpected candidate label: {best_prompt}")
    return prompt_to_attribute[best_prompt]


def _tag_image(classifier, image):
    """Choose one best matching clothing item, colour, and fashion style."""
    return {
        "clothing_item": _best_matching_attribute(
            classifier, image, CLOTHING_CANDIDATES
        ),
        "colour": _best_matching_attribute(classifier, image, COLOUR_CANDIDATES),
        "fashion_style": _best_matching_attribute(
            classifier, image, STYLE_CANDIDATES
        ),
    }


def tag_fashion_attributes(force_reprocess=False):
    """Tag Fashion rows in posts.csv and preserve every existing CSV column.

    Existing Fashion rows with all three attributes are skipped unless
    force_reprocess=True. Rows not marked Fashion are never sent to CLIP.
    """
    if not POSTS_FILE.exists():
        print(f"Posts CSV not found: {POSTS_FILE.relative_to(PROJECT_ROOT)}")
        return

    try:
        posts = pd.read_csv(POSTS_FILE)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        print(f"Could not read posts CSV: {error}")
        return

    if "image_path" not in posts.columns or "status" not in posts.columns:
        print("Cannot tag images: posts.csv must contain image_path and status columns.")
        return

    # Add only the requested output columns; keep all other columns and records.
    for column in ATTRIBUTE_COLUMNS:
        if column not in posts.columns:
            posts[column] = pd.NA

    is_fashion = posts["status"].astype(str).str.strip().str.casefold() == "fashion"
    if force_reprocess:
        rows_to_process = list(posts.index[is_fashion])
    else:
        has_all_attributes = posts[ATTRIBUTE_COLUMNS].notna().all(axis=1)
        rows_to_process = list(posts.index[is_fashion & ~has_all_attributes])

    if not rows_to_process:
        print("No Fashion images need attribute tagging.")
        try:
            posts.to_csv(POSTS_FILE, index=False)
        except OSError as error:
            print(f"Could not save attribute columns to posts.csv: {error}")
        return

    try:
        classifier = _load_classifier()
    except Exception as error:
        print(f"Could not load CLIP model '{MODEL_NAME}': {error}")
        print("Check your internet connection and Transformers/PyTorch installation.")
        return

    tagged_count = 0
    skipped_count = 0
    total = len(rows_to_process)

    for progress, row_index in enumerate(rows_to_process, start=1):
        stored_path = posts.at[row_index, "image_path"]
        if "image_name" in posts.columns and pd.notna(posts.at[row_index, "image_name"]):
            image_name = str(posts.at[row_index, "image_name"])
        else:
            image_name = Path(str(stored_path)).name
        print(f"[{progress}/{total}] Processing {image_name}")

        if pd.isna(stored_path) or not str(stored_path).strip():
            print("  Skipped: image_path is empty.")
            skipped_count += 1
            continue

        # Collector paths are relative to the project root; absolute paths work too.
        image_path = Path(str(stored_path))
        if not image_path.is_absolute():
            image_path = PROJECT_ROOT / image_path

        try:
            with Image.open(image_path) as source_image:
                image = source_image.convert("RGB")
        except (FileNotFoundError, UnidentifiedImageError, OSError, ValueError) as error:
            print(f"  Skipped: could not open image ({error}).")
            skipped_count += 1
            continue

        try:
            attributes = _tag_image(classifier, image)
        except Exception as error:
            print(f"  Skipped: CLIP could not detect attributes ({error}).")
            skipped_count += 1
            continue

        for column, value in attributes.items():
            posts.at[row_index, column] = value
        tagged_count += 1
        print(
            f"  Clothing item: {attributes['clothing_item']}\n"
            f"  Colour: {attributes['colour']}\n"
            f"  Fashion style: {attributes['fashion_style']}"
        )

    try:
        posts.to_csv(POSTS_FILE, index=False)
    except OSError as error:
        print(f"Could not save attribute results to posts.csv: {error}")
        return

    print(f"Attribute tagging complete: {tagged_count} tagged, {skipped_count} skipped.")


if __name__ == "__main__":
    tag_fashion_attributes()
