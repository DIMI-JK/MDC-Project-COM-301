
# ==========================================
# REVORA MODEL TRAINING
# TF-IDF + LINGUISTIC FEATURES + LINEAR SVM
# ==========================================

import pandas as pd
import joblib

from pathlib import Path

from sklearn.model_selection import train_test_split, GridSearchCV

from sklearn.pipeline import Pipeline, FeatureUnion

from sklearn.feature_extraction.text import TfidfVectorizer

from sklearn.svm import LinearSVC

from sklearn.preprocessing import StandardScaler, FunctionTransformer

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

from model.linguistic_features import extract_linguistic_features


# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATASET_FILE = BASE_DIR / "dataset.csv"

MODEL_FILE = BASE_DIR / "fake_review_svm_linguistic.joblib"

ERROR_FILE = BASE_DIR / "svm_linguistic_misclassified.csv"


# ==========================================
# LOAD DATASET
# ==========================================

if not DATASET_FILE.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATASET_FILE}"
    )

df = pd.read_csv(DATASET_FILE)

df = df.dropna(
    subset=["review_text", "label"]
).copy()

df["review_text"] = df["review_text"].astype(str)

df = df.drop_duplicates(
    subset="review_text"
)

X = df["review_text"]
y = df["label"]


# ==========================================
# TRAIN TEST SPLIT
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# ==========================================
# FEATURE EXTRACTION
# ==========================================

combined_features = FeatureUnion([

    (
        "tfidf",
        TfidfVectorizer()
    ),

    (
        "linguistic",
        Pipeline([

            (
                "extract",
                FunctionTransformer(
                    extract_linguistic_features,
                    validate=False
                )
            ),

            (
                "scale",
                StandardScaler(with_mean=False)
            )

        ])
    )

])


# ==========================================
# MODEL PIPELINE
# ==========================================

pipeline = Pipeline([

    ("features", combined_features),

    (
        "classifier",
        LinearSVC(max_iter=20000)
    )

])


# ==========================================
# HYPERPARAMETER TUNING
# ==========================================

param_grid = {

    "features__tfidf__ngram_range": [
        (1, 2),
        (1, 3)
    ],

    "features__tfidf__min_df": [
        2,
        5
    ],

    "features__tfidf__sublinear_tf": [
        True
    ],

    "classifier__C": [
        0.5,
        1,
        2,
        5
    ]

}


grid_search = GridSearchCV(

    pipeline,

    param_grid,

    scoring="f1_macro",

    cv=3,

    n_jobs=-1,

    verbose=2

)


print("Starting model training...")

grid_search.fit(X_train, y_train)

best_model = grid_search.best_estimator_


# ==========================================
# MODEL EVALUATION
# ==========================================

predictions = best_model.predict(X_test)


print("\nBest parameters:")
print(grid_search.best_params_)

print("\nBest CV Macro F1:")
print(grid_search.best_score_)

print("\nTest Accuracy:")
print(accuracy_score(y_test, predictions))

print("\nClassification Report:")
print(classification_report(y_test, predictions))

print("\nConfusion Matrix:")

print(
    confusion_matrix(
        y_test,
        predictions,
        labels=["CG", "OR"]
    )
)


# ==========================================
# SAVE MODEL
# ==========================================

joblib.dump(
    best_model,
    MODEL_FILE
)

print("\nModel saved successfully:")
print(MODEL_FILE)


# ==========================================
# SAVE MISCLASSIFIED REVIEWS
# ==========================================

errors = pd.DataFrame({

    "review_text": X_test.reset_index(drop=True),

    "actual_label": y_test.reset_index(drop=True),

    "predicted_label": predictions

})

errors = errors[
    errors["actual_label"] != errors["predicted_label"]
].copy()

errors["error_type"] = (
    errors["actual_label"].astype(str)
    + " -> "
    + errors["predicted_label"].astype(str)
)

errors.to_csv(
    ERROR_FILE,
    index=False
)


print("\nTotal test reviews:", len(X_test))

print("Correct predictions:", len(X_test) - len(errors))

print("Misclassified reviews:", len(errors))

print("\nError breakdown:")
print(errors["error_type"].value_counts())

print("\nREVORA model training completed.")
