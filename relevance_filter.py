"""Use CLIP zero-shot classification to filter posts for fashion relevance."""

from pathlib import Path

import pandas as pd
from PIL import Image, UnidentifiedImageError


# Resolve paths from this file so the script works from any current directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
POSTS_FILE = PROJECT_ROOT / "dataset" / "posts.csv"
MODEL_NAME = "openai/clip-vit-base-patch16"

# CLIP compares every description with the image. These are relative similarity
# scores, not calibrated probabilities.
FASHION_LABELS = [
    "A person wearing fashionable clothing.",
    "A product photograph of shirts, jeans and trousers.",
    "A photograph of dresses, skirts and jackets.",
    "A photograph of shoes, handbags and fashion accessories.",
    "A streetwear or traditional fashion outfit.",
]
NON_FASHION_LABELS = [
    "A landscape photograph of mountains, lakes, rivers and forests.",
    "A photograph of food and restaurant dishes.",
    "A photograph of animals and wildlife.",
    "A photograph of buildings and architecture.",
    "A photograph of cars and vehicles.",
    "A photograph of household objects.",
]
CLASS_LABELS = FASHION_LABELS + NON_FASHION_LABELS

# The strongest category must reach this score before either class is chosen.
# A small margin avoids confident decisions when fashion and non-fashion match
# the image almost equally well. Tune both values for your dataset.
REJECTION_THRESHOLD = 0.20
CLASSIFICATION_MARGIN = 0.05


def _load_classifier():
    """Load the pretrained Hugging Face CLIP zero-shot image classifier."""
    from transformers import pipeline

    return pipeline(
        task="zero-shot-image-classification",
        model=MODEL_NAME,
    )


def _classify_image(classifier, image):
    """Compare the strongest fashion and non-fashion category matches.

    Weak matches and close competition are classified as Uncertain rather than
    forcing the image into either class. The returned score is the strongest
    matching category's CLIP similarity score, not a probability.
    """
    results = classifier(image, candidate_labels=CLASS_LABELS)
    scores_by_label = {result["label"]: float(result["score"]) for result in results}

    missing_labels = set(CLASS_LABELS) - set(scores_by_label)
    if missing_labels:
        raise ValueError("CLIP did not return scores for all candidate categories.")

    # Each group is represented by its single strongest matching description.
    fashion_category = max(FASHION_LABELS, key=scores_by_label.get)
    non_fashion_category = max(NON_FASHION_LABELS, key=scores_by_label.get)
    fashion_score = scores_by_label[fashion_category]
    non_fashion_score = scores_by_label[non_fashion_category]

    if fashion_score >= non_fashion_score:
        detected_category = fashion_category
        strongest_score = fashion_score
        score_margin = fashion_score - non_fashion_score
        strongest_class = "Fashion"
    else:
        detected_category = non_fashion_category
        strongest_score = non_fashion_score
        score_margin = non_fashion_score - fashion_score
        strongest_class = "Not Fashion"

    if strongest_score < REJECTION_THRESHOLD or score_margin < CLASSIFICATION_MARGIN:
        status = "Uncertain"
    else:
        status = strongest_class

    return status, strongest_score, detected_category


def filter_fashion_posts(force_reprocess=False):
    """Classify pending CSV images and save their labels and confidence scores.

    By default, rows already marked Fashion or Not Fashion are skipped.
    Pass force_reprocess=True to classify those rows again.
    """
    if not POSTS_FILE.exists():
        print(f"Posts CSV not found: {POSTS_FILE.relative_to(PROJECT_ROOT)}")
        return

    try:
        posts = pd.read_csv(POSTS_FILE)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        print(f"Could not read posts CSV: {error}")
        return

    if "image_path" not in posts.columns:
        print("Cannot classify posts: posts.csv has no image_path column.")
        return

    if "status" not in posts.columns:
        posts["status"] = "Pending"
    else:
        posts["status"] = posts["status"].fillna("Pending")

    # Keep existing CSV columns and values; add result columns when needed.
    if "confidence" not in posts.columns:
        posts["confidence"] = pd.NA
    if "detected_category" not in posts.columns:
        posts["detected_category"] = pd.NA

    # Save the new column even if loading the model fails.
    try:
        posts.to_csv(POSTS_FILE, index=False)
    except OSError as error:
        print(f"Could not update posts CSV: {error}")
        return

    if force_reprocess:
        rows_to_process = list(posts.index)
    else:
        already_classified = posts["status"].astype(str).str.strip().str.casefold()
        rows_to_process = list(
            posts.index[
                ~already_classified.isin({"fashion", "not fashion", "uncertain"})
            ]
        )

    if not rows_to_process:
        print("No images to classify. All posts are already classified.")
        return

    try:
        classifier = _load_classifier()
    except Exception as error:
        print(f"Could not load CLIP model '{MODEL_NAME}': {error}")
        print("Check your internet connection and Transformers/PyTorch installation.")
        return

    classified_count = 0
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

        # Collector paths are project-relative; absolute paths also work.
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
            status, confidence, detected_category = _classify_image(classifier, image)
        except Exception as error:
            print(f"  Skipped: CLIP could not classify this image ({error}).")
            skipped_count += 1
            continue

        posts.at[row_index, "status"] = status
        posts.at[row_index, "confidence"] = confidence
        posts.at[row_index, "detected_category"] = detected_category
        classified_count += 1
        print(
            f"  Predicted category: {detected_category}\n"
            f"  Classification: {status}\n"
            f"  Similarity score: {confidence:.4f}"
        )

    try:
        posts.to_csv(POSTS_FILE, index=False)
    except OSError as error:
        print(f"Could not save classification results to posts.csv: {error}")
        return

    print(f"Classification complete: {classified_count} classified, {skipped_count} skipped.")


if __name__ == "__main__":
    filter_fashion_posts()
