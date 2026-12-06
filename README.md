# REVORA — AI-Powered Fake Review Detection

REVORA is a review-analysis project designed to help users assess the credibility of product reviews. It combines a browser extension, a Flask backend, review collection, and a machine-learning prediction pipeline to flag potentially fake or suspicious reviews.

> **Note:** A model prediction is an automated estimate, not proof that a review is fake. Use results as an aid to evaluation.

## Features

- **Product-page workflow:** Use the REVORA browser extension while viewing a supported product page.
- **Review scraping:** Collect product reviews through the scraper module.
- **Machine-learning analysis:** Predict review labels using a trained Support Vector Machine (SVM) model.
- **CSV-based predictions:** Run predictions on review data supplied in a CSV file, independently of the Flask web route.
- **Review insights:** Display analysis results in the extension side panel.
- **CSV export:** Export the displayed review results for further analysis.

## Project Structure

The project is organized around the following components. File names may differ slightly depending on your local copy.

```text
REVORA/
├── app.py                         # Flask backend and API
├── scrape.py                      # Review scraper
├── predict.py                     # CSV input and model prediction pipeline
├── svmopt.py                       # SVM training / optimization utilities
├── fake_review_svm.joblib # Trained model artifact
├── requirements.txt                # Python dependencies
├── background.js                   # Browser extension background logic
├── sidepanel.js                    # Extension side-panel behavior
├── sidepanel.html                  # Extension side-panel UI
├── manifest.json                   # Browser extension configuration
└── README.md                       # Project documentation
```

Check the actual filenames in your repository and update this tree if needed.

## Technology Stack

- **Python**
- **Flask** — backend/API
- **Flask-CORS** — cross-origin requests from the extension
- **Pandas / NumPy** — CSV handling and data processing
- **Scikit-learn** — SVM model and machine-learning utilities
- **Joblib** — loading and saving the trained model
- **Playwright** — browser automation for review scraping
- **HTML, CSS, JavaScript** — browser extension interface and logic

## Requirements

- Python 3.10+ recommended
- Google Chrome or a compatible Chromium-based browser
- Internet access for scraping product pages
- A trained model file compatible with the installed scikit-learn version

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

If Playwright is used by the scraper, install its Chromium browser:

```bash
playwright install chromium
```

## Setup

1. Clone or download the REVORA project into a local folder.
2. Open a terminal in the project directory.
3. Create and activate a virtual environment (recommended):

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Confirm that the trained model artifact is present in the expected location. If the model is stored elsewhere, update the model path in the prediction code.

## Running REVORA

### 1. Start the Flask backend

From the project root, run:

```bash
python app.py
```

The backend should print its local address and port in the terminal. Keep this process running while using the browser extension.

> If your Flask app uses a different startup command or port, follow the configuration in `app.py`.

### 2. Load the browser extension

1. Open Chrome and navigate to `chrome://extensions`.
2. Enable **Developer mode**.
3. Select **Load unpacked**.
4. Choose the REVORA extension directory containing `manifest.json`.
5. Open a supported Flipkart product page.
6. Click the REVORA extension icon to open its side panel.
7. Use the analysis control to fetch and analyze reviews.
8. Export the results to CSV when the download option is available.

## CSV Prediction Workflow

The prediction pipeline is intended to accept a CSV file and generate predictions without requiring the Flask app to perform model inference itself.

1. Prepare a CSV file containing the review text and any required input columns.
2. Check the column names and preprocessing expectations in `predict.py`.
3. Run the prediction script using the command supported by your local implementation. For example:

   ```bash
   python predict.py
   ```

4. Review the output file or prediction results produced by the script.

**Important:** The exact input column, output filename, and command-line arguments depend on the current implementation of `predict.py`. Confirm those details in the script before running it on a new dataset.

## Scraping Reviews

Run the scraper from the project directory using the command defined by your scraper:

```bash
python scrape.py
```

The scraper may require a product URL, browser settings, or other configuration. Check its source code for the required inputs and output CSV location.

Scrape only pages you are authorized to access. Respect the website's terms, rate limits, and applicable laws. Avoid collecting personal or sensitive information.

## Model

REVORA uses a trained SVM classifier to estimate whether review text is genuine or potentially fake.

- The model artifact is loaded by the prediction pipeline.
- Input text should be processed using the same preprocessing and feature-generation steps used during training.
- Predictions depend on the training data and model quality.
- The classifier may make false-positive and false-negative predictions.

If retraining or replacing the model, ensure the training and inference pipelines use compatible preprocessing and feature representations. Keep the model artifact and its required dependencies version-compatible.

## Troubleshooting

### “Please open a valid Flipkart product page”

- Confirm the active tab is a supported product page.
- Make sure the page URL matches the product URL patterns recognized by the extension.
- Reload the product page and reopen the REVORA side panel.
- Check the extension background/service-worker console for URL detection errors.

### The Analyze button does not work

- Confirm the Flask backend is running.
- Verify the API URL configured in the extension matches the backend address and port.
- Check the browser extension console and Flask terminal for errors.
- Ensure the extension has permission to access the relevant page and backend.

### Backend connection errors

- Start the Flask app before triggering analysis.
- Check for port conflicts or incorrect API routes.
- Verify CORS settings if the browser blocks the request.
- Confirm the frontend request format matches the Flask endpoint.

### Model or prediction errors

- Ensure the model file exists at the path used by `predict.py`.
- Verify CSV column names and data types.
- Use the same feature extraction and preprocessing as model training.
- Install compatible dependency versions if loading a serialized scikit-learn model fails.

### CSV download issues

- Check that prediction results are available before exporting.
- Confirm the extension creates a valid CSV Blob and triggers the download.
- Check browser download permissions and the Downloads folder.

## Responsible Use

REVORA is an experimental decision-support tool. Its predictions should not be treated as definitive judgments about a reviewer, seller, or product. Validate results against additional evidence and use the system responsibly.

## Development

Potential areas for improvement:

- More robust product-page and review extraction
- Better handling of missing, duplicate, and multilingual reviews
- Model evaluation using precision, recall, F1-score, and confusion matrices
- Transparent explanations for review classifications
- Improved error handling and loading states in the extension
- Test coverage for scraper, API, and prediction pipeline
- Configurable API endpoints and model paths

## License

No license has been specified yet. Add a license file and update this section before distributing the project publicly.

---

**REVORA** — Review credibility analysis with machine learning.
