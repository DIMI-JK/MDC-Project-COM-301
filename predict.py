
import sys
from pathlib import Path

import joblib
import pandas as pd


# ==========================================
# PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "fake_review_svm.joblib"

INPUT_CSV = BASE_DIR / "flipkart_reviews.csv"

OUTPUT_CSV = BASE_DIR / "review_predictions.csv"


# ==========================================
# LOAD TRAINED MODEL
# ==========================================

def load_model(model_path=MODEL_PATH):

    model_path = Path(model_path)

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Trained SVM model not found: {model_path}"
        )

    print("Loading trained SVM model...")

    model = joblib.load(model_path)

    print("Model loaded successfully.")

    return model


# ==========================================
# LOAD SCRAPED REVIEWS
# ==========================================

def load_reviews(input_file=INPUT_CSV):

    input_file = Path(input_file)

    if not input_file.is_file():
        raise FileNotFoundError(
            f"Input review file not found: {input_file}"
        )

    print("Loading scraped reviews...")

    df = pd.read_csv(input_file)

    if df.empty:
        raise ValueError("The scraped reviews CSV is empty.")

    if "text" in df.columns:
        text_column = "text"

    elif "review_text" in df.columns:
        text_column = "review_text"

    else:
        raise ValueError(
            "No review text column found. "
            "Expected 'text' or 'review_text'."
        )

    df["text"] = (
        df[text_column]
        .fillna("")
        .astype(str)
    )

    print(f"Loaded {len(df)} reviews.")

    return df


# ==========================================
# PREDICT REVIEW AUTHENTICITY
# ==========================================

def predict_reviews(
    input_file=INPUT_CSV,
    output_file=OUTPUT_CSV,
    model_path=MODEL_PATH
):

    print("\nStarting REVORA prediction pipeline...")

    # Load existing trained model
    model = load_model(model_path)

    # Load scraped reviews
    df = load_reviews(input_file)

    print("Predicting review authenticity...")

    # Initialize predictions
    df["prediction"] = "Not Evaluated"

    # Ignore empty review text
    valid_mask = df["text"].str.strip().ne("")

    if valid_mask.any():

        valid_reviews = df.loc[valid_mask, "text"]

        predictions = model.predict(
            valid_reviews.tolist()
        )

        df.loc[valid_mask, "prediction"] = predictions

    evaluated_count = int(valid_mask.sum())

    print(f"Total reviews: {len(df)}")
    print(f"Evaluated reviews: {evaluated_count}")
    print(f"Not evaluated: {len(df) - evaluated_count}")

    # Save predictions
    output_file = Path(output_file)

    df.to_csv(output_file, index=False)

    print("\nPredictions saved successfully:")
    print(output_file)

    print("\nPrediction distribution:")
    print(df["prediction"].value_counts())

    print("\nPrediction pipeline completed.")

    return df


# ==========================================
# STANDALONE EXECUTION
# ==========================================

def main():

    try:

        predict_reviews(
            input_file=INPUT_CSV,
            output_file=OUTPUT_CSV,
            model_path=MODEL_PATH
        )

    except Exception as error:

        print(
            f"\nPREDICTION ERROR: {error}",
            file=sys.stderr
        )

        sys.exit(1)


if __name__ == "__main__":
    main()
