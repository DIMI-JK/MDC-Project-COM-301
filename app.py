
# ==========================================
# REVORA FLASK BACKEND
# ==========================================

import asyncio
import threading

from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

from scrape import Url, scrape_reviews
from predict import predict_reviews


# ==========================================
# INITIALIZATION
# ==========================================

app = Flask(__name__)

CORS(app)

BASE_DIR = Path(__file__).resolve().parent

INPUT_CSV = BASE_DIR / "flipkart_reviews.csv"

OUTPUT_CSV = BASE_DIR / "review_predictions.csv"

# Correct existing linguistic SVM model
MODEL_FILE = BASE_DIR / "fake_review_svm.joblib"

analysis_lock = threading.Lock()


# ==========================================
# HOME
# ==========================================

@app.route("/", methods=["GET"])
def home():

    return """
    <html>
        <body style="font-family:Arial;text-align:center;padding:50px">
            <h1>REVORA</h1>
            <h2>Fake Review Detection System</h2>
            <p>Flask Backend is Running Successfully!</p>
            <a href="/health">Check Backend Health</a>
        </body>
    </html>
    """


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/health", methods=["GET"])
def health():

    return jsonify({

        "status": "success",

        "message": "REVORA backend is running",

        "model_available": MODEL_FILE.is_file(),
        "api": {"analyze": "/analyze", "download": "/download"}

    })


# ==========================================
# VALIDATE FLIPKART URL
# ==========================================

def validate_product_url(product_url):

    if not isinstance(product_url, str) or not product_url.strip():

        raise ValueError(
            "Please provide a valid Flipkart URL."
        )

    product_url = product_url.strip()

    parsed = urlparse(product_url)

    hostname = (parsed.hostname or "").lower()

    valid_host = (
        hostname == "flipkart.com"
        or hostname.endswith(".flipkart.com")
    )

    valid_path = (
        "/p/" in parsed.path
        or "/product-reviews/" in parsed.path
    )

    if (
        parsed.scheme != "https"
        or not valid_host
        or parsed.port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
        or not valid_path
    ):

        raise ValueError(
            "Please provide a valid Flipkart product or review page URL."
        )

    # Return the URL string.
    # Url() will be applied once before scraping.
    return product_url


# ==========================================
# NORMALIZE PREDICTION
# ==========================================

def normalize_prediction(value):

    label = str(value).strip().upper()

    if label in {
        "CG",
        "1",
        "FAKE",
        "FAKE REVIEW"
    }:

        return "CG (Fake)"

    if label in {
        "OR",
        "0",
        "GENUINE",
        "GENUINE REVIEW"
    }:

        return "OR (Genuine)"

    if label in {
        "NOT PREDICTED",
        "NOT EVALUATED",
        "NAN",
        "",
        "NONE"
    }:

        return "Not evaluated"

    return str(value)


# ==========================================
# ANALYZE REVIEWS
# ==========================================

@app.route("/analyze", methods=["POST"])
def analyze():

    if not analysis_lock.acquire(blocking=False):

        return jsonify({

            "status": "error",

            "error": (
                "Another analysis is currently running. "
                "Please try again shortly."
            )

        }), 429

    try:

        # ----------------------------------
        # GET REQUEST DATA
        # ----------------------------------

        data = request.get_json(silent=True) or {}

        product_url = validate_product_url(
            data.get("product_url")
        )


        # ----------------------------------
        # CHECK MODEL
        # ----------------------------------

        if not MODEL_FILE.is_file():

            return jsonify({

                "status": "error",

                "error": (
                    f"Trained SVM model not found at: {MODEL_FILE}"
                )

            }), 500


        # ----------------------------------
        # STEP 1: SCRAPE REVIEWS
        # ----------------------------------

        app.logger.info(
            "REVORA: Starting review scraping..."
        )

        scrape_url = Url(product_url)

        scraped_reviews = asyncio.run(
            scrape_reviews(scrape_url)
        )

        app.logger.info(
            "REVORA: Scraped %d reviews.",
            len(scraped_reviews)
        )


        if not scraped_reviews:

            return jsonify({

                "status": "error",

                "error": (
                    "No reviews were extracted from Flipkart. The page may have changed, "
                "loaded no reviews, or shown a bot-check/CAPTCHA. Check the backend "
                "logs and try a Flipkart product-reviews URL."
                )

            }), 400


        if not INPUT_CSV.is_file():

            return jsonify({

                "status": "error",

                "error": (
                    "Scraped review CSV was not created."
                )

            }), 500


        # ----------------------------------
        # STEP 2: RUN PREDICTION
        # ----------------------------------

        app.logger.info(
            "REVORA: Starting SVM prediction..."
        )

        prediction_result = predict_reviews(

            input_file=INPUT_CSV,

            output_file=OUTPUT_CSV,

            model_path=MODEL_FILE

        )


        # ----------------------------------
        # STEP 3: LOAD PREDICTION CSV
        # ----------------------------------

        if not OUTPUT_CSV.is_file():

            raise RuntimeError(
                "Prediction output CSV was not created."
            )


        df = pd.read_csv(OUTPUT_CSV)


        if df.empty:

            raise RuntimeError(
                "Prediction output CSV is empty."
            )


        if "prediction" not in df.columns:

            raise RuntimeError(
                "Prediction column is missing."
            )


        if len(df) != len(scraped_reviews):

            raise RuntimeError(
                "Mismatch between scraped reviews "
                "and prediction records."
            )


        # ----------------------------------
        # STEP 4: NORMALIZE PREDICTIONS
        # ----------------------------------

        df["prediction"] = df["prediction"].apply(
            normalize_prediction
        )


        # ----------------------------------
        # STEP 5: PREPARE FRONTEND DATA
        # ----------------------------------

        if "text" not in df.columns:

            if "review_text" in df.columns:

                df["text"] = df["review_text"]

            else:

                df["text"] = ""


        if "title" not in df.columns:

            df["title"] = ""


        if "rating" not in df.columns:

            df["rating"] = None


        # Convert NaN values to JSON-safe values
        df = df.astype(object).where(
            pd.notna(df),
            None
        )


        reviews = df.to_dict(
            orient="records"
        )


        # ----------------------------------
        # STEP 6: CALCULATE SUMMARY
        # ----------------------------------

        evaluated_df = df[
            df["prediction"] != "Not evaluated"
        ]


        fake_count = int(
            (
                evaluated_df["prediction"]
                == "CG (Fake)"
            ).sum()
        )


        genuine_count = int(
            (
                evaluated_df["prediction"]
                == "OR (Genuine)"
            ).sum()
        )


        total_reviews = len(df)

        evaluated_count = len(evaluated_df)

        not_evaluated = (
            total_reviews - evaluated_count
        )


        genuine_percentage = (
            genuine_count / evaluated_count * 100
            if evaluated_count else 0
        )


        fake_percentage = (
            fake_count / evaluated_count * 100
            if evaluated_count else 0
        )


        # ----------------------------------
        # STEP 7: SEND RESPONSE
        # ----------------------------------

        app.logger.info(
            "REVORA: Analysis completed successfully."
        )


        return jsonify({

            "status": "success",

            "summary": {

                "total": total_reviews,

                "evaluated": evaluated_count,

                "not_evaluated": not_evaluated,

                "genuine": genuine_count,

                "fake": fake_count,

                "genuine_percentage": round(
                    genuine_percentage, 2
                ),

                "fake_percentage": round(
                    fake_percentage, 2
                )

            },

            "reviews": reviews

        })


    except ValueError as error:

        return jsonify({

            "status": "error",

            "error": str(error)

        }), 400


    except Exception as error:

        app.logger.exception(
            "REVORA analysis failed."
        )

        return jsonify({

            "status": "error",

            "error": str(error),

            "message": str(error)

        }), 500


    finally:

        analysis_lock.release()


# ==========================================
# DOWNLOAD CSV
# ==========================================

@app.route("/download", methods=["GET"])
def download():

    if not OUTPUT_CSV.is_file():

        return jsonify({

            "status": "error",

            "message": "No analysis results available."

        }), 404


    return send_file(

        OUTPUT_CSV,

        as_attachment=True,

        download_name="REVORA_review_predictions.csv"

    )


# ==========================================
# RUN SERVER
# ==========================================

if __name__ == "__main__":

    print("======================================")
    print("       REVORA BACKEND STARTING")
    print("======================================")

    print(
        "Model path:",
        MODEL_FILE
    )

    print(
        "Model available:",
        MODEL_FILE.is_file()
    )

    app.run(

        host="127.0.0.1",

        port=5000,

        debug=False,

        use_reloader=False,

        threaded=True

    )
